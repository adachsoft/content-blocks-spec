# Content Blocks Specification 1.0 (draft)

Status: **draft**. This document is normative. The requirement keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are used as described in RFC 2119.

## 1. Purpose and scope

Content Blocks is a JSON format for rich article bodies. A producer (a backend API, a content pipeline or an editor) writes it, and a consumer (a website, an app, a video or social post generator) renders it.

Goals:

- **Presentation-free.** A document describes *what* the content is, not how it looks. Each consumer applies its own design.
- **Media anywhere.** Any number of images, galleries, videos, 3D models, charts and other media can sit at any position between text blocks.
- **Extensible without coordination.** New block types and inline nodes can be added by the spec or by a single site without breaking existing consumers.
- **Safe.** No raw HTML. Every value is data that a consumer renders with escaping.
- **Verifiable.** Claims can cite sources, and sources are structured, so citations and fact-checks are machine-readable.

Out of scope: article metadata (title, slug, SEO, authors, status), storage, editing UI and styling. Those belong to the systems that embed a Content Blocks document.

## 2. Document

A document is a JSON object:

```json
{
  "spec": "content-blocks/1.0",
  "blocks": [ ... ],
  "assets": { "<asset-id>": { ... } },
  "sources": { "<source-id>": { ... } }
}
```

| Field | Required | Description |
|---|---|---|
| `spec` | yes | Format identifier and version, `content-blocks/<major>.<minor>`. |
| `blocks` | yes | Ordered list of blocks (§3). This is the reading order. |
| `assets` | no | Media used by blocks, keyed by asset id (§5). An asset MAY be referenced by many blocks. |
| `sources` | no | Bibliography, keyed by source id (§6). |

Ids (`block.id`, asset keys, source keys) MUST match `^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$`. Block ids MUST be unique in the document. They are stable anchors for deep links, comments and diffs.

## 3. Blocks

Every block has the same envelope:

```json
{
  "id": "b7",
  "type": "image",
  "version": 1,
  "layout": "wide",
  "data": { "asset": "trex-skull" },
  "fallback": { "text": [ { "type": "text", "text": "Photo of a T. rex skull." } ] }
}
```

| Field | Required | Description |
|---|---|---|
| `id` | yes | Unique block id. |
| `type` | yes | Block type (§3.2). |
| `version` | no | Version of the block type's `data` schema, an integer ≥ 1. Default `1`. |
| `data` | yes | Type-specific payload, an object. |
| `layout` | no | Placement hint (§3.1). |
| `fallback` | no | What a consumer shows if it cannot render this block (§7). |
| `anchor` | no | Human-readable fragment id for links, e.g. `"skull-size"`. Unique if present. |

### 3.1 Layout hints

`layout` is a hint and a consumer MAY ignore it (e.g. on narrow screens).

| Value | Meaning |
|---|---|
| `inline` | Default. Width of the text column. |
| `wide` | Wider than the text column. |
| `full` | Full viewport width. |
| `float-start` | Floats at the start side (left in LTR); following text wraps around it. |
| `float-end` | Floats at the end side (right in LTR). |

### 3.2 Block types and namespaces

- **Core types** are defined in this spec. Name pattern `^[a-z][a-z0-9_]*$`, e.g. `image`.
- **Extension types** are defined by anyone else. Name pattern `^[a-z0-9][a-z0-9-]*:[a-z][a-z0-9_]*$`. The prefix is a namespace owned by the site or vendor, e.g. `saurix:size_comparison`.

A namespace owner publishes a JSON Schema for each of its types, in its own repository. Core types MUST NOT be redefined by extensions.

A block whose type matches the core pattern but is not defined in the spec version the reader implements is a core type from a newer minor version. Validators MUST accept it (envelope only) and consumers treat it as unknown (§7).

## 4. Core block types (version 1)

Inline text (`Inline`) is defined in §8. All `caption` fields are `Inline`.

### Text

| Type | `data` |
|---|---|
| `paragraph` | `text`: Inline (required). |
| `heading` | `level`: 2–4 (required; level 1 is the page title, owned by the embedding system), `text`: Inline (required). |
| `list` | `style`: `bullet` or `ordered` (required), `items`: array of ListItem (required, ≥ 1). ListItem: `{ "text": Inline, "items"?: ListItem[] }`, nesting depth ≤ 3. |
| `quote` | `text`: Inline (required), `attribution`: Inline, `source`: source id. |
| `callout` | `tone`: `info`, `note`, `tip`, `warning` or `fact` (required), `title`: plain string, `text`: array of Inline paragraphs (required, ≥ 1). |
| `key_points` | `title`: plain string, `items`: array of Inline (required, 1–10). A short summary list, usually near the top. |
| `table` | `caption`, `header_rows`: 0–2 (default 1), `rows`: array of rows, each an array of Inline cells (required, all rows equal length), `source`: source id. |
| `code` | `language`: plain string, `content`: plain string (required). |
| `divider` | empty object. |

### Media

| Type | `data` |
|---|---|
| `image` | `asset`: asset id of kind `image` (required), `caption`, `alt`: plain string overriding the asset's `alt`, `decorative`: boolean (if true the image has no text alternative). |
| `gallery` | `display`: `grid` or `carousel` (default `grid`), `items`: array of `{ "asset": id, "caption"?: Inline, "alt"?: string }` (required, 2–50). |
| `comparison` | Two images compared with a slider: `before`, `after`: `{ "asset": id, "label"?: string }` (both required), `caption`. |
| `video` | Either `asset` (kind `video`) or `provider` + `video_id` (`provider`: `youtube` or `vimeo`). `caption`, `start_seconds`, `poster`: asset id of kind `image`. |
| `model_3d` | `asset`: asset id of kind `model_3d` (required), `poster`: image asset id, `caption`, `auto_rotate`: boolean (default true), `scale_reference_meters`: number. |
| `audio` | `asset`: asset id of kind `audio` (required), `caption`, `transcript`: Inline. |

### Data and references

| Type | `data` |
|---|---|
| `chart` | See §4.1. |
| `embed` | `provider`: one of `youtube`, `vimeo`, `x`, `instagram`, `tiktok`, `bluesky`, `mastodon`, `spotify` (required), `url`: https URL (required), `caption`. Consumers MUST build embed markup themselves from the URL; producers MUST NOT supply HTML. |
| `entity_card` | `entity`: EntityRef (§8.3, required), `note`: Inline. The consumer resolves the entity and renders a card in its own way. |
| `product` | `title`: plain string (required), `url`: https URL (required), `image`: image asset id, `description`: Inline, `price`: `{ "amount": string decimal, "currency": ISO 4217 }`, `merchant`: plain string, `relationship`: `affiliate`, `sponsored` or `editorial` (required). Consumers MUST mark `affiliate`/`sponsored` links as such (e.g. `rel="sponsored"`) and SHOULD show a disclosure. |
| `faq` | `items`: array of `{ "question": plain string, "answer": Inline }` (required, 1–30). Consumers MAY emit FAQPage structured data. |
| `citation_list` | `title`: plain string. Renders the bibliography of all cited sources at this position. If absent, consumers SHOULD append one at the end when sources are cited. |

### 4.1 Chart

Charts are data, not pictures, so every consumer can render them in its own style and they remain accessible and indexable.

```json
{
  "chart_type": "bar",
  "title": "Body length of large theropods",
  "description": "Spinosaurus is the longest, T. rex the heaviest.",
  "x": { "label": "Species", "type": "category" },
  "y": { "label": "Length", "unit": "m", "type": "linear" },
  "series": [
    { "name": "Length", "points": [ ["Tyrannosaurus", 12.3], ["Giganotosaurus", 12.5], ["Spinosaurus", 14] ] }
  ],
  "source": "src-paul-2016"
}
```

| Field | Description |
|---|---|
| `chart_type` | Required: `bar`, `column`, `line`, `area`, `scatter`, `pie`. |
| `title` | Required plain string. |
| `description` | Required plain string: a one-sentence takeaway, used as the text alternative. |
| `x`, `y` | Axes: `label` (string), `unit` (string), `type`: `category`, `linear`, `log` or `time` (ISO 8601 values). `pie` has no axes. |
| `series` | Required, 1–12. Each `{ "name": string, "points": [[x, y], ...] }`; `x` is a string or number per the axis type, `y` is a number or null (gap). |
| `source` | Source id for the data. |

Consumers MUST provide a non-visual alternative (e.g. a data table) generated from `series`.

## 5. Assets

```json
"trex-skull": {
  "kind": "image",
  "url": "https://example.com/media/trex-skull.webp",
  "mime_type": "image/webp",
  "width": 1600, "height": 1067,
  "alt": "Fossil skull of Tyrannosaurus rex in side view",
  "credit": { "author": "Jane Doe", "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/", "source_url": "https://commons.wikimedia.org/..." },
  "ai_generated": false,
  "variants": [ { "url": "https://example.com/media/trex-skull-800.webp", "width": 800, "mime_type": "image/webp" } ]
}
```

| Field | Required | Description |
|---|---|---|
| `kind` | yes | `image`, `video`, `audio`, `model_3d`, `file`. |
| `url` | yes | Absolute `https` URL or a root-relative path (`/media/...`) resolved against the consumer's origin. |
| `mime_type` | yes | e.g. `image/webp`, `video/mp4`, `model/gltf-binary`. |
| `width`, `height` | images, videos | Pixels. Lets consumers reserve space and avoid layout shift. |
| `duration_seconds` | videos, audio | Number. |
| `alt` | images | Text alternative. An `image` block whose asset has no `alt` MUST set `alt` or `decorative: true`. |
| `credit` | no | `author`, `license`, `license_url`, `source_url`. Consumers MUST display it when `license` requires attribution. |
| `ai_generated` | no | Boolean, default false. Consumers SHOULD label AI-generated media. |
| `variants` | no | Alternative renditions (sizes, formats) for responsive delivery. |
| `captions` | videos | Array of `{ "url", "language" }` WebVTT tracks. |

## 6. Sources

```json
"src-brusatte-2010": {
  "type": "journal_article",
  "title": "Tyrannosaur paleobiology: new research on ancient exemplar organisms",
  "authors": ["Brusatte, S. L.", "Norell, M. A.", "Carr, T. D."],
  "year": 2010,
  "container": "Science",
  "volume": "329", "pages": "1481-1485",
  "doi": "10.1126/science.1193304",
  "url": "https://doi.org/10.1126/science.1193304",
  "accessed": "2026-12-02",
  "reliability": "peer_reviewed"
}
```

| Field | Required | Description |
|---|---|---|
| `type` | yes | `journal_article`, `book`, `book_chapter`, `database`, `museum`, `website`, `news`, `dataset`, `other`. |
| `title` | yes | Plain string. |
| `authors` | no | Array of strings, "Family, Given" form recommended. |
| `year` | no | Integer. |
| `container` | no | Journal, book or site name. |
| `publisher`, `volume`, `issue`, `pages` | no | Strings. |
| `doi` | no | DOI without the `https://doi.org/` prefix. |
| `url` | no | `https` URL. At least one of `doi` or `url` SHOULD be present. |
| `accessed` | no | ISO date when an online source was read. |
| `reliability` | no | `peer_reviewed`, `institutional`, `secondary`, `unknown`. |

## 7. Fallback and unknown content

A consumer will meet types it does not know: a newer core type, an older consumer, or another site's extension. Rules:

1. A consumer MUST NOT fail on an unknown block type, unknown block `version`, unknown inline node type or unknown field.
2. For an unknown block it MUST render `fallback` if present, else skip the block.
3. `fallback` is `{ "text"?: Inline, "asset"?: image asset id, "url"?: https URL }`. If more than one is present the consumer renders the image, then the text, then a link.
4. Producers SHOULD include `fallback` on every extension block and on core blocks introduced after 1.0.
5. A consumer that knows a type but only an older `version` MUST treat the block as unknown.
6. A consumer MUST ignore fields it does not know (tolerant reader).

## 8. Inline text

`Inline` is an array of inline nodes. Each node has a `type`.

### 8.1 Core inline nodes

| Type | Fields | Rendering |
|---|---|---|
| `text` | `text` (required string), `marks`: array of `strong`, `em`, `code`, `sub`, `sup`, `strike` | The text with the marks applied. |
| `link` | `href` (required; `https`, `http`, `mailto` or a root-relative path), `children`: Inline (required) | A hyperlink. |
| `cite` | `source` (required source id), `locator`: string (e.g. `"p. 12"`), `children`: Inline (optional) | A citation marker (e.g. a footnote number) after `children`. |
| `entity` | `entity`: EntityRef (required), `children`: Inline (required) | A reference to a thing the consumer knows; it MAY link it to that thing's page. |
| `break` | — | A line break inside the block. |

Text MUST NOT contain markup; consumers MUST escape it.

### 8.2 Unknown inline nodes

Extension inline nodes use the same namespace rule as blocks (`saurix:era`). A consumer that does not know a node MUST render its `children` if present, else its `text` if present, else nothing.

### 8.3 EntityRef

`{ "type": "<entity type>", "id": "<id or slug>" }`, e.g. `{ "type": "dinosaur", "id": "tyrannosaurus" }`. Entity types are defined by the embedding system, not by this spec. A consumer that cannot resolve an entity renders the `children` text only.

## 9. Validation

A producer MUST validate a document before publishing it:

1. JSON Schema: `schemas/document.schema.json` (structure, core block `data`, inline nodes, assets, sources).
2. Referential rules, which JSON Schema cannot express. Each has an error code:

| Code | Rule |
|---|---|
| `duplicate_block_id` | Block ids are unique. |
| `duplicate_anchor` | Anchors are unique. |
| `unknown_asset` | Every referenced asset id exists in `assets`. |
| `asset_kind_mismatch` | A referenced asset has the kind the block requires. |
| `unknown_source` | Every referenced source id exists in `sources`. |
| `missing_alt` | Every non-decorative image has a text alternative. |
| `heading_level_skip` | A heading is at most one level deeper than the previous heading (the first heading is level 2). |
| `table_row_length` | All table rows have the same number of cells. |
| `unsafe_url` | URLs use allowed schemes only (the JSON Schema already rejects most of them; the code is for validators that check URLs separately). |

Validators SHOULD report all problems at once as a list of `{ "code", "path", "message" }`, where `path` is a JSON Pointer (RFC 6901).

Extension blocks are validated against their namespace's schema when the validator knows it; otherwise only the envelope is validated.

## 10. Delivery and capability negotiation

A document travels inside the embedding system's own API (e.g. as the `body` field of an article). Media type when served alone: `application/vnd.content-blocks+json; version=1.0`.

A consumer MAY tell the producer which block types it renders with the request header:

```
Content-Blocks-Accept: paragraph@1, heading@1, image@1, chart@1, saurix:size_comparison@1
```

A producer receiving it MAY replace blocks the consumer does not support with their fallback before responding. The header only helps; consumers MUST still follow §7.

## 11. Versioning

- `spec` major version changes only for breaking changes to the envelope, inline model or the meaning of core fields.
- Minor versions add core block types, inline node types or optional fields. Consumers of `1.x` read any `1.y` document.
- A breaking change to one core block type's `data` is a new block `version`, not a new spec major.
- Extension namespaces version their own types the same way.

## 12. Conformance

`examples/valid/*.json` MUST pass validation. Each `examples/invalid/*.json` MUST fail with the error code named in its `expect` file entry (`examples/invalid/expectations.json`). Implementations (validators and renderers in any language) SHOULD run these fixtures in their test suites.
