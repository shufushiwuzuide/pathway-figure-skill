# model.json schema (source-bound-pathway-figure/1.0)

The model is the semantic master. The figure renders from it; the verifier reads
the figure back against it; the result.json echoes it for independent re-check.

## Top level

| field | type | meaning |
|-|-|-|
| `schema` | string | must be `source-bound-pathway-figure/1.0` |
| `title` | string | figure title (optional) |
| `entities` | array | every biological entity drawn |
| `relations` | array | every interaction edge drawn |
| `groups` | array | compartments and complexes |
| `charts` | array | optional data charts (bar/line/scatter) drawn from source tables |
| `encoding` | object | optional data→visual mapping |
| `figure_constraints` | object | optional size/readability bounds |
| `uncertainty` | array | unresolved names/directions/conflicts；每项带 `category` 三类分别说明：`material_missing`（材料缺失）/ `cannot_judge`（无法判断）/ `run_failed`（运行失败） |
| `_sources` | array | `{path, sha256}` of parsed materials |

## entity

| field | required | meaning |
|-|-|-|
| `id` | yes | stable unique id (used as SVG gid) |
| `label` | yes | the source label shown in the figure |
| `bio_class` | yes | gene / protein / receptor / complex / family / small_molecule / cell / process / compartment / candidate |
| `compartment` | no | extracellular / membrane / cytoplasm / cytosol / organelle / nucleus |
| `membrane_spanning` | no | true for a receptor that crosses the membrane |
| `synonyms` | no | alternate names (for disambiguation, not merged ids) |
| `authoritative_id` | no | HGNC/UniProt etc., only when the source supplies it |
| `value` | no | numeric value for data encoding |
| `data_evidence` | no | `{quote, locator, source}` for that numeric value and unit |
| `evidence` | yes | `{quote, locator, source}` verbatim from parse_sources.py |

`candidate` is the only non-terminal class, produced by `extract_model.py`; a
submitted model must resolve it or the figure is partial.

## relation

| field | required | meaning |
|-|-|-|
| `id` | yes | stable id (SVG gid) |
| `from` / `to` | yes | entity ids; statement subject/object, NOT layout direction |
| `type` | yes | activates / inhibits / binds / phosphorylates / ubiquitinates / acetylates / methylates / modifies / recruits / transports / associates / unknown |
| `direction` | no | forward (default) / reverse / unknown |
| `direct` | no | true (default) or false for indirect/inferred evidence |
| `label` | no | override the type's default glyph (P, Ub, Ac, Me, …) |
| `value` | no | numeric value for edge-width encoding |
| `evidence` | yes | `{quote, locator, source}` verbatim |

`from`/`to` follow the sentence: "A phosphorylates B" ⇒ from=A, to=B, type=
phosphorylates. The renderer places the arrowhead/bar on `to`; the verifier
checks that geometry.

## group

| field | required | meaning |
|-|-|-|
| `id` | yes | id |
| `kind` | yes | extracellular / membrane / cytoplasm / cytosol / organelle / nucleus / cell / tissue / complex |
| `label` | no | label drawn on the band/box |
| `members` | yes | entity ids inside this compartment or complex |
| `evidence` | yes | `{quote, locator, source}` |

`complex` is a molecular complex (its members are subunits); the compartment
kinds are spatial. A `membrane_spanning` entity must be a member of a `membrane`
group (or have `compartment: membrane`).

## chart

| field | required | meaning |
|-|-|-|
| `id` | yes | chart id (used as the artifact filename suffix) |
| `type` | yes | bar / line / scatter |
| `categories` | bar/line | x-axis category labels |
| `series` | yes | `{name, values[, errors]}` for bar/line; `{name, x, y}` for scatter |
| `title` / `x_label` / `y_label` | no | title and axis labels |
| `data_evidence` | yes | `{quote, locator, source}` for the plotted numbers |
| `candidate` | no | true = unresolved proposal from extract_model.py; must be resolved |

Every plotted number must trace to `data_evidence`; a chart without it is a
model error. A `candidate` chart is skipped at render (reported, not silently
drawn). Chart series for bar/line must share one length; scatter `x`/`y` must be
equal-length.

## encoding

```json
"encoding": {
  "node_fill": {"label":"log2FC","domain":[-1,1],
                "colors":["#2166AC","#F7F7F7","#B2182B"],"missing":"#E5E7EB","unit":"log2FC"},
  "edge_width": {"label":"confidence","domain":[0,1],"range":[1.0,4.0]},
  "node_size": {"label":"expression","domain":[0,100],"range":[0.5,1.5],"missing":1.0}
}
```

Three channels carry data meaning: `node_fill` (colour), `edge_width` (stroke
width in points), and `node_size` (node scale factor). `domain` is the numeric
range, `colors` is 2 or 3 hex stops (3-stop midpoint = domain midpoint),
`missing` is the colour or size for unreported values, `range` is the width or
size span. A `value` without `data_evidence` is a model error; a value outside
`domain` is clamped and reported as a warning, never hidden.
