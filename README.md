# content-blocks-spec

Content Blocks is an open JSON format for rich article bodies. Any backend can produce it and any frontend can render it in its own design.

- Text, headings, lists, tables, quotes and callouts.
- Media anywhere in the text: images (with layout hints such as `wide` or `float-end`), galleries, before/after comparisons, videos, audio and 3D models.
- Data-driven charts, FAQ, product cards, entity cards (links to things your site knows), citations with a structured bibliography.
- Extensible: sites add their own namespaced block types (`mysite:timeline`) with a `fallback`, and older consumers never break.
- Safe: no raw HTML anywhere.

## Layout

| Path | Content |
|---|---|
| `docs/spec.md` | The normative specification. Start here. |
| `schemas/document.schema.json` | JSON Schema (draft 2020-12) for a document. |
| `spec/core.yaml` | OpenAPI 3.1: the shared schema component, the `Content-Blocks-Accept` header and the optional type registry endpoint. |
| `examples/valid/` | Documents every validator MUST accept. |
| `examples/invalid/` | Documents every validator MUST reject; `expectations.json` maps each file to the expected error code. |
| `tools/validate.py` | Reference validator (schema + referential rules). |

## Validate

```sh
pip install 'jsonschema>=4.18'
python3 tools/validate.py my-article.json
python3 tools/validate.py --conformance
```

## Lint the OpenAPI file

```sh
npx @redocly/cli lint
```

## Versioning

Semantic versioning. Minor versions add block types, inline node types or optional fields; consumers of `1.x` read every `1.y` document. Breaking changes go into a new major version. Readers MUST ignore unknown fields and fall back on unknown types (see `docs/spec.md` §7 and §11).

## Standards

JSON Schema 2020-12, OpenAPI 3.1, RFC 9457 problem details, RFC 6901 JSON Pointer, RFC 2119 requirement keywords.
