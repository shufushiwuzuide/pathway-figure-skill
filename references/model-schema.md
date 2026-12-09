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
| `encoding` | object | optional data→visual mapping |
| `figure_constraints` | object | optional size/readability bounds |
| `uncertainty` | array | unresolved names/directions/conflicts |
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

## encoding

```json
"encoding": {
  "node_fill": {"label":"log2FC","domain":[-1,1],
                "colors":["#2166AC","#F7F7F7","#B2182B"],"missing":"#E5E7EB","unit":"log2FC"},
  "edge_width": {"label":"confidence","domain":[0,1],"range":[1.0,4.0]}
}
```

Only these two channels carry data meaning. `domain` is the numeric range,
`colors` is 2 or 3 hex stops (3-stop midpoint = domain midpoint), `missing` is
the colour for unreported values, `range` is the stroke width in points.
A `value` without `data_evidence` is a model error; a value outside `domain` is
clamped and reported as a warning, never hidden.
