# Examples

`examples/synthetic-rtk/` is the only bundled example. It is an **explicitly
synthetic interface fixture** (not a real paper, not a case answer): a ligand
binds a transmembrane receptor, followed by two phosphorylation steps, nuclear
import, target transcription, a negative feedback loop, an indirect unknown
relation, and node-fill/edge-width data encodings. Its quotes and locators point
to a fictitious source block to demonstrate the evidence fields.

Run the interface end to end:

```bash
python scripts/model_check.py examples/synthetic-rtk/model.json
python scripts/make_figure.py examples/synthetic-rtk/model.json -o /tmp/example.svg --report /tmp/example-layout.json
python scripts/verify_figure.py examples/synthetic-rtk/model.json /tmp/example.svg --pdf /tmp/example.pdf --png /tmp/example_300dpi.png --out /tmp/example-verify.json
```

Expected: `model_check` exits 0 with warnings only for the unknown/indirect
relation; `make_figure` writes `example.svg`, `example.pdf`, `example_300dpi.png`;
`verify_figure` exits 0 with `failures: []`.

No example is a precomputed answer to any official case.
