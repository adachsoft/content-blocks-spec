#!/usr/bin/env python3
"""Reference validator for Content Blocks documents (schema + referential rules, spec section 9).

Usage:
  python3 tools/validate.py FILE...      validate documents, print problems as JSON lines
  python3 tools/validate.py --conformance run examples/valid and examples/invalid
"""
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "schemas" / "document.schema.json").read_text())
VALIDATOR = Draft202012Validator(SCHEMA)

# Block type -> list of (JSON path inside data, required asset kind).
ASSET_REFS = {
    "image": [("asset", "image")],
    "gallery": [("items[].asset", "image")],
    "comparison": [("before.asset", "image"), ("after.asset", "image")],
    "video": [("asset", "video"), ("poster", "image")],
    "model_3d": [("asset", "model_3d"), ("poster", "image")],
    "audio": [("asset", "audio")],
    "product": [("image", "image")],
}
SOURCE_REFS = {"quote": ["source"], "table": ["source"], "chart": ["source"]}
URL_OK = re.compile(r"^(https?://|mailto:|/[^/]|#)")


def pointer(*parts):
    return "/" + "/".join(str(p).replace("~", "~0").replace("/", "~1") for p in parts)


def walk(value, path):
    """Yields (value, path) for a dotted path with [] meaning every list item."""
    if not path:
        yield value, []
        return
    head, _, rest = path.partition(".")
    many = head.endswith("[]")
    key = head[:-2] if many else head
    if not isinstance(value, dict) or key not in value:
        return
    child = value[key]
    if many:
        if isinstance(child, list):
            for i, item in enumerate(child):
                for v, p in walk(item, rest):
                    yield v, [key, i] + p
    else:
        for v, p in walk(child, rest):
            yield v, [key] + p


def inline_nodes(value, path):
    """Yields every inline node (dict with 'type') found anywhere under value."""
    if isinstance(value, dict):
        if "type" in value and ("text" in value or "children" in value or "source" in value or "href" in value or "entity" in value):
            yield value, path
        for k, v in value.items():
            yield from inline_nodes(v, path + [k])
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from inline_nodes(v, path + [i])


def validate(doc):
    problems = []
    for err in VALIDATOR.iter_errors(doc):
        problems.append({"code": "schema", "path": pointer(*err.absolute_path), "message": err.message})
    if problems:
        return problems

    assets = doc.get("assets", {})
    sources = doc.get("sources", {})
    ids, anchors = set(), set()
    last_level = 1
    for bi, block in enumerate(doc["blocks"]):
        base = ["blocks", bi]
        if block["id"] in ids:
            problems.append({"code": "duplicate_block_id", "path": pointer(*base, "id"), "message": f"Block id '{block['id']}' is not unique."})
        ids.add(block["id"])
        if "anchor" in block:
            if block["anchor"] in anchors:
                problems.append({"code": "duplicate_anchor", "path": pointer(*base, "anchor"), "message": f"Anchor '{block['anchor']}' is not unique."})
            anchors.add(block["anchor"])

        btype, data = block["type"], block["data"]
        known_v1 = block.get("version", 1) == 1
        if known_v1:
            for ref_path, kind in ASSET_REFS.get(btype, []):
                for asset_id, p in walk(data, ref_path):
                    if asset_id not in assets:
                        problems.append({"code": "unknown_asset", "path": pointer(*base, "data", *p), "message": f"Asset '{asset_id}' does not exist."})
                    elif assets[asset_id]["kind"] != kind:
                        problems.append({"code": "asset_kind_mismatch", "path": pointer(*base, "data", *p), "message": f"Asset '{asset_id}' must be of kind '{kind}'."})
            for key in SOURCE_REFS.get(btype, []):
                if key in data and data[key] not in sources:
                    problems.append({"code": "unknown_source", "path": pointer(*base, "data", key), "message": f"Source '{data[key]}' does not exist."})
            if btype == "image" and not data.get("decorative") and "alt" not in data and data["asset"] in assets and "alt" not in assets[data["asset"]]:
                problems.append({"code": "missing_alt", "path": pointer(*base, "data"), "message": "Image has no text alternative."})
            if btype == "gallery":
                for ii, item in enumerate(data["items"]):
                    if "alt" not in item and item["asset"] in assets and "alt" not in assets[item["asset"]]:
                        problems.append({"code": "missing_alt", "path": pointer(*base, "data", "items", ii), "message": "Gallery image has no text alternative."})
            if btype == "heading":
                if data["level"] > last_level + 1:
                    problems.append({"code": "heading_level_skip", "path": pointer(*base, "data", "level"), "message": f"Heading level {data['level']} follows level {last_level}."})
                last_level = data["level"]
            if btype == "table":
                lengths = {len(r) for r in data["rows"]}
                if len(lengths) > 1:
                    problems.append({"code": "table_row_length", "path": pointer(*base, "data", "rows"), "message": "Table rows have different lengths."})
        if "fallback" in block and "asset" in block["fallback"] and block["fallback"]["asset"] not in assets:
            problems.append({"code": "unknown_asset", "path": pointer(*base, "fallback", "asset"), "message": "Fallback asset does not exist."})

        for node, p in inline_nodes(block, []):
            if node.get("type") == "cite" and node.get("source") not in sources:
                problems.append({"code": "unknown_source", "path": pointer(*base, *p), "message": f"Cited source '{node.get('source')}' does not exist."})
            if node.get("type") == "link" and not URL_OK.match(node.get("href", "")):
                problems.append({"code": "unsafe_url", "path": pointer(*base, *p, "href"), "message": "Link uses a disallowed scheme."})
    return problems


def conformance():
    ok = True
    for f in sorted((ROOT / "examples" / "valid").glob("*.json")):
        probs = validate(json.loads(f.read_text()))
        print(("PASS" if not probs else "FAIL"), f.relative_to(ROOT), probs or "")
        ok &= not probs
    expectations = json.loads((ROOT / "examples" / "invalid" / "expectations.json").read_text())
    for name, code in sorted(expectations.items()):
        probs = validate(json.loads((ROOT / "examples" / "invalid" / name).read_text()))
        hit = any(p["code"] == code for p in probs)
        print(("PASS" if hit else "FAIL"), f"examples/invalid/{name}", f"expected {code}, got {[p['code'] for p in probs]}")
        ok &= hit
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["--conformance"]:
        sys.exit(0 if conformance() else 1)
    failed = False
    for name in sys.argv[1:]:
        for p in validate(json.loads(Path(name).read_text())):
            failed = True
            print(json.dumps({"file": name, **p}))
    sys.exit(1 if failed else 0)
