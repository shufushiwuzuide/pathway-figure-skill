#!/usr/bin/env python3
"""Assemble result.json for the pathway figure workorder.

Echoes every field of the case's output_contract (dict or list) at top level,
filling known fields and marking unknown ones null with a reason. Always adds the
standard evidence/traceability fields: editable source, exported artifacts,
entity/relation table, sources, uncertainty, change records, and honest status.
"""
import argparse
import json
import os
import sys

KNOWN = {
    "editable_source": None, "editable_svg": None, "svg": None, "source_file": None,
    "exported_artifacts": None, "png": None, "pdf": None, "rendered_preview": None,
    "figure": None, "diagram": None, "model": None, "model_json": None,
    "entity_relation_table": None, "entities": None, "relations": None,
    "verification_report": None, "sources": None, "change_records": None,
    "status": None, "uncertainty": None,
}

UNCERTAINTY_CLASSES = ("material_missing", "cannot_judge", "run_failed")


def uncertainty_items(model, verify, svg, pdf, png, null_reasons):
    """Fold every uncertainty source into the three named classes required by the
    task: material_missing / cannot_judge / run_failed. Never a flat string."""
    items = []
    for u in model.get("uncertainty", []):
        if isinstance(u, dict) and u.get("category") in UNCERTAINTY_CLASSES:
            items.append(u)
        else:
            items.append({"category": "cannot_judge", "note": str(u)})
    if not model.get("entities"):
        items.append({"category": "material_missing",
                      "note": "no entities resolved from source material"})
    for f in (verify or {}).get("failures", []):
        items.append({"category": "run_failed", "note": f})
    for w in (verify or {}).get("warnings", []):
        items.append({"category": "cannot_judge", "note": w})
    for fld, reason in (null_reasons or {}).items():
        items.append({"category": "cannot_judge", "note": "%s: %s" % (fld, reason)})
    if not (svg and pdf and png):
        items.append({"category": "run_failed",
                      "note": "missing render/export artifact (svg/pdf/png)"})
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--layout", default=None)
    ap.add_argument("--verify", default=None)
    ap.add_argument("--change", default=None)
    ap.add_argument("--svg", default=None)
    ap.add_argument("--pdf", default=None)
    ap.add_argument("--png", default=None)
    ap.add_argument("--status", default="complete")
    ap.add_argument("-o", "--out", required=True)
    args = ap.parse_args()

    with open(args.case, "r", encoding="utf-8-sig") as f:
        case = json.load(f)
    with open(args.model, "r", encoding="utf-8-sig") as f:
        model = json.load(f)

    case_id = case.get("case_id") or case.get("id") or case.get("challenge_id") or "unknown"
    contract = case.get("output_contract", {})

    layout = verify = change = {}
    if args.layout and os.path.isfile(args.layout):
        layout = json.load(open(args.layout, "r", encoding="utf-8-sig"))
    if args.verify and os.path.isfile(args.verify):
        verify = json.load(open(args.verify, "r", encoding="utf-8-sig"))
    if args.change and os.path.isfile(args.change):
        change = json.load(open(args.change, "r", encoding="utf-8-sig"))

    # standard deliverables
    svg = os.path.abspath(args.svg) if args.svg else None
    pdf = os.path.abspath(args.pdf) if args.pdf else None
    png = os.path.abspath(args.png) if args.png else None
    model_path = os.path.abspath(args.model)

    editable_source = {"figure_svg": svg, "model_json": model_path,
                       "note": "SVG keeps editable <text> and id-tagged layers; model.json is the semantic master."}
    exported = {}
    for name, p in (("png_300dpi", png), ("pdf_vector", pdf)):
        if p and os.path.isfile(p):
            exported[name] = {"path": p, "bytes": os.path.getsize(p)}
    etr = {"entities": [{"id": e.get("id"), "label": e.get("label"),
                         "bio_class": e.get("bio_class"), "compartment": e.get("compartment"),
                         "value": e.get("value"), "evidence": e.get("evidence")}
                        for e in model.get("entities", [])],
           "relations": [{"id": r.get("id"), "from": r.get("from"), "to": r.get("to"),
                          "type": r.get("type"), "direction": r.get("direction"),
                          "direct": r.get("direct"), "evidence": r.get("evidence")}
                         for r in model.get("relations", [])]}
    sources = {"materials": [], "note": "sha256 of each parsed source from parse_sources.py"}
    for fentry in (model.get("_sources") or []):
        sources["materials"].append({"path": fentry.get("path"), "sha256": fentry.get("sha256")})

    final_status = args.status
    if verify.get("status") == "fail":
        final_status = "partial"
    if not svg or not pdf or not png:
        final_status = "partial"

    result = {
        "case_id": case_id,
        "status": final_status,
        "editable_source": editable_source,
        "exported_artifacts": exported,
        "entity_relation_table": etr,
        "verification_report": verify,
        "layout_report": layout,
        "charts": model.get("charts", []),
        "chart_artifacts": layout.get("charts", []) if isinstance(layout, dict) else [],
        "sources": sources,
        "uncertainty": model.get("uncertainty", []),
        "change_records": change.get("change_records", []) if isinstance(change, dict) else change,
        "figure_constraints": model.get("figure_constraints", {}),
        "encoding": model.get("encoding", {}),
    }

    # echo output_contract fields
    if isinstance(contract, dict):
        fields = list(contract.keys())
    elif isinstance(contract, list):
        fields = [c if isinstance(c, str) else c.get("name", c.get("field", "?")) for c in contract]
    else:
        fields = []
    def contract_value(fld):
        fl = fld.lower().replace("-", "_")
        if fl in ("svg", "editable_svg", "source_file", "editable_source", "figure", "diagram"):
            return svg or editable_source
        if fl in ("png", "rendered_preview"):
            return png
        if fl == "pdf":
            return pdf
        if fl in ("model", "model_json"):
            return model_path
        if fl == "exported_artifacts":
            return exported
        if fl == "entity_relation_table":
            return etr
        if fl == "entities":
            return etr["entities"]
        if fl == "relations":
            return etr["relations"]
        if fl in ("verification_report", "verification"):
            return verify
        if fl == "sources":
            return sources
        if fl == "change_records":
            return result.get("change_records")
        return None

    for fld in fields:
        if fld in result:
            continue
        filled = contract_value(fld)
        if filled is not None:
            result[fld] = filled
        else:
            result[fld] = None
            result.setdefault("null_reasons", {})[fld] = "not produced"

    result["uncertainty"] = uncertainty_items(
        model, verify, svg, pdf, png, result.get("null_reasons"))

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": final_status, "case_id": case_id, "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
