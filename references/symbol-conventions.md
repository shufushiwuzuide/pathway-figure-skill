# Drawing grammar and symbol conventions

The renderer reads `symbols/symbols.json` for the single source of truth of
relation end markers and entity shapes. Legend, renderer, verifier and editor all
use the same definitions, so a change in the JSON propagates everywhere.

## Relation end markers

| type | end marker | default label |
|-|-|-|
| activates | arrowhead | — |
| inhibits | bar | — |
| binds / associates | none | — |
| phosphorylates | arrowhead | P |
| ubiquitinates | arrowhead | Ub |
| acetylates | arrowhead | Ac |
| methylates | arrowhead | Me |
| modifies | arrowhead | modifies |
| recruits | arrowhead | recruits |
| transports | arrowhead | transports |
| unknown | none | ? |

- `direct: false` or `direction: unknown` → dashed stroke.
- The arrowhead/bar lands on `to` (the sentence object), which the verifier
  checks geometrically where derivable.

## Entity shapes (bio_class)

| class | shape | notes |
|-|-|-|
| gene | ellipse | italic label if the source does |
| protein | rounded box | |
| receptor | rounded box, distinct fill | crosses the membrane band |
| complex | hexagon | members in a `complex` group |
| family | dashed rounded box | not a single molecule |
| small_molecule | circle | |
| cell | large rounded box | |
| process | dashed ellipse | not a physical entity |
| compartment | band/box | drawn via groups |

## Traceability attributes

Every artist carries `id` = its model id (SVG gid), so a checker can map a drawn
element back to the entity/relation and its `evidence`. Evidence stays in
model.json and result.json; the figure stays clean.

## Legend

The legend lists every relation type actually used, marks dashed = indirect/
unknown, and lists each data encoding channel with its colour/width range. A
legend entry that does not match the drawn colour or width is a defect the
verifier flags.

## Editable-source guarantee

- SVG text is kept as `<text>` (not paths), so a label can be changed in an SVG
  editor and re-exported.
- PDF keeps selectable text (fonttype 42).
- PNG is 300 dpi with a white background.
- Structural edits go through model.json → re-render, never through hand-editing
  the SVG to fake a fix.
