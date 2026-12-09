# pathway-figure

A reusable Agent Skill for **biological mechanism and pathway figures**. It turns
source material into an editable, source-traceable diagram: extract biological
entities and interactions with verbatim evidence, map them to
gene/protein/receptor/complex/compartment classes and
activation/inhibition/binding/PTM/recruitment/transport semantics, lay out the
receptor–cytosol–nucleus topology, encode numeric data into colour/width with a
matching legend, render an editable SVG + vector PDF + 300-dpi PNG in one
matplotlib step (no external converter), and read the figure back to verify every
element, marker and legend.

## Layout

```
SKILL.md                      # runtime workflow
README.md                     # this file
SUBMISSION.md                 # 好任务/好作品/好效果
GITHUB_URL.txt                # public repo link
scripts/
  parse_sources.py            # materials -> locator-indexed inventory (sha256 + text)
  extract_model.py            # deterministic candidate entity/relation scaffold
  model_check.py              # pre-render biological/model validation
  make_figure.py              # model.json -> editable SVG + PDF + 300-dpi PNG
  verify_figure.py            # figure read-back consistency check
  write_result.py             # result.json (echoes output_contract)
  edit_figure.py              # source-preserving local SVG edits
  smoke_test.py               # full-chain self-check on the synthetic example
symbols/symbols.json          # relation end markers + entity shapes (single source of truth)
references/
  biological-rules.md         # naming / relation / topology / data rules
  model-schema.md             # model.json fields and finding codes
  symbol-conventions.md       # drawing grammar and traceability
  output-schema.md            # result.json contract
examples/
  synthetic-rtk/              # explicit synthetic interface fixture (not a case answer)
```

## Minimal invocation

```bash
python scripts/model_check.py examples/synthetic-rtk/model.json
python scripts/make_figure.py examples/synthetic-rtk/model.json -o figure.svg --report layout.json
python scripts/verify_figure.py examples/synthetic-rtk/model.json figure.svg --pdf figure.pdf --png figure_300dpi.png --out verify.json
python scripts/smoke_test.py --work /tmp/smoke
```

Python 3.9+, `matplotlib` only. No network, no cairosvg/browser, no installation
step. At evaluation time files live under `/skills/weekly-skill`.

## Limits

Statistical testing, differential analysis, experimental design and decorative
illustration without a source are out of scope. Unknown direction is drawn dashed
with `?`; indirect evidence is dashed; a missing value is drawn with the missing
colour and never as zero.
