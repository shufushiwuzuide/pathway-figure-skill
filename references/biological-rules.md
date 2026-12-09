# Biological rules for reading mechanism material

These rules bound the Agent's reading so the figure states biology, not a
plausible-looking but wrong pathway.

## 1. Entity naming and disambiguation

- **Gene vs protein**: a gene symbol and its protein product are different
  entities. Follow the source's orthography (italic gene, roman protein where the
  source distinguishes); do not merge them.
- **Species prefix**: keep prefixes that disambiguate orthologs (e.g. h/Hs for
  human, m/Mm for mouse); a bare symbol is not the same as its prefixed form.
- **Synonyms and old names**: record under `synonyms`; draw the source's name,
  note the synonym. Do not invent a canonical name.
- **Complex vs family vs member**: a complex (multi-subunit assembly) is one
  `complex` entity with member subunits in its group; a family (set of related
  genes/proteins) is not a single molecule — draw the member the source names.
- **IDs**: fill `authoritative_id` only when the source supplies it; an
  unverifiable ID is worse than none.

## 2. Relation semantics

| wording | type | figure |
|-|-|-|
| activates, promotes, induces, upregulates, stimulates, drives | activates | arrowhead |
| inhibits, suppresses, represses, blocks, antagonizes, downregulates | inhibits | end bar |
| binds, interacts with, associates with | binds / associates | line (no head) |
| phosphorylates / dephosphorylates | phosphorylates / modifies | arrow + P |
| ubiquitinates / ubiquitilates | ubiquitinates | arrow + Ub |
| acetylates / methylates | acetylates / methylates | arrow + Ac / Me |
| recruits | recruits | arrow + recruits |
| translocates, imports, transports, localizes | transports | arrow + transports |
| generic "modifies" without stated chemistry | modifies | arrow + modifies |

- A plain co-occurrence or correlation is **not** a directed edge; it is either
  omitted or an `associates`/`unknown` edge with `direct: false`.
- **Unknown direction** → `direction: unknown`, dashed, `?`; never guess a
  canonical pathway direction from memory.
- **Indirect/inferred evidence** → `direct: false`, dashed. Do not upgrade
  correlation to causation.

## 3. Topology and compartments

- Receptor–cytosol–nucleus hierarchy: extracellular ligand (rank 0), membrane
  receptor (rank 1, membrane-spanning), cytosolic transducers (rank 2), nuclear
  effectors (rank 3).
- A transmembrane receptor must cross the membrane band, not sit inside it or in
  the cytosol.
- A phosphorylated state in a different compartment is a different entity id
  (e.g. ERK_c, ERK_n) with a `synonyms`/`uncertainty` note, not the same node.
- Branches, parallel modules and feedback loops must all be present; a feedback
  edge may run against the rank order (that is its meaning).

## 4. Data encoding

- Only encode numbers the source actually supplies; a missing value is drawn with
  the `missing` colour and default width, never as zero.
- Each encoded `value` needs its own `data_evidence` (the sentence/table that
  gives that number and unit). Reading a colour off a figure to "recover" a value
  is not allowed.

## 5. What this skill does not do

No statistical testing, no differential analysis, no experimental design, no
novel discovery. It draws what the material states, at the material's strength,
and refuses to draw what it cannot quote.
