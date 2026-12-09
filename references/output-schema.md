# result.json output contract

Every case returns one structured result under `/app/output/result.json`. It
echoes the case's own `output_contract` fields at top level and always adds the
standard traceability fields below.

## Standard fields

| field | meaning |
|-|-|
| `case_id` | the case identifier from case.json |
| `status` | `complete` / `partial` (honest; partial if any deliverable missing or any verification failed) |
| `editable_source` | `{figure_svg, model_json, note}` — both SVG and model.json are masters |
| `exported_artifacts` | `{png_300dpi: {path, bytes}, pdf_vector: {path, bytes}}` |
| `entity_relation_table` | entities + relations with evidence, echoed from model.json |
| `verification_report` | verify_figure.py output (failures/warnings) |
| `layout_report` | make_figure.py output (sizes, warnings) |
| `sources` | `{materials: [{path, sha256}]}` |
| `uncertainty` | unresolved names, unknown directions, conflicts, warnings |
| `change_records` | edit history `{op, id, before, after, reason}` |
| `encoding` | the data→visual mapping used |

## Contract echoing

`write_result.py` reads `case.json["output_contract"]` (dict or list) and ensures
every field exists at the top level, filled when known and `null` + a
`null_reasons` entry when not produced. Missing files or failed verification set
`status: partial` and the reason, never a fake success.

## Honesty rules

- A figure with unresolved `candidate` entities is partial.
- A missing value is `null` with the `missing` colour; it is not zero.
- Export or render failure is recorded with the failing backend; the result is
  partial, not silently "complete".
- Scientific correctness is judged by the native LLM judge against the source;
  script pass/fail does not substitute for biological judgement.
