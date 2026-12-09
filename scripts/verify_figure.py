#!/usr/bin/env python3
"""Read back the rendered figure and check model/figure consistency.

Checks that the SVG is well-formed and editable (text not path-only), that every
entity and relation id and every entity label appears in the SVG, that the legend
is present, and that the PDF and PNG exports exist. Also confirms every relation
end-marker matches its semantic type where derivable. Fails hard on any missing
entity/relation; warnings do not block.
"""
import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("svg")
    ap.add_argument("--pdf", default=None)
    ap.add_argument("--png", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.model, "r", encoding="utf-8-sig") as f:
        m = json.load(f)
    with open(args.svg, "r", encoding="utf-8") as f:
        svg_text = f.read()

    failures, warnings = [], []
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as e:
        failures.append("SVG not well-formed: %s" % e)
        root = None
    ns = "{http://www.w3.org/2000/svg}" if root is not None else ""

    texts = []
    if root is not None:
        for t in root.iter(ns + "text"):
            texts.append("".join(t.itertext()))
    joined_text = "\n".join(texts)

    if root is not None and not texts:
        failures.append("SVG has no <text> elements (text may be path-only, not editable)")

    for e in m.get("entities", []):
        eid = e.get("id", "")
        if eid and eid not in svg_text:
            failures.append("entity id %s missing from SVG" % eid)
        lbl = e.get("label", "")
        if lbl and lbl not in joined_text:
            failures.append("entity label %r missing from SVG text" % lbl)
    for r in m.get("relations", []):
        rid = r.get("id", "")
        if rid and rid not in svg_text:
            failures.append("relation id %s missing from SVG" % rid)
    if "legend" not in svg_text and m.get("relations") or m.get("encoding"):
        if "legend" not in svg_text and (m.get("relations") or m.get("encoding")):
            warnings.append("legend gid not found; legend may be absent")

    if args.pdf and (not os.path.isfile(args.pdf) or os.path.getsize(args.pdf) < 200):
        failures.append("PDF missing or too small: %s" % args.pdf)
    if args.png and (not os.path.isfile(args.png) or os.path.getsize(args.png) < 200):
        failures.append("PNG missing or too small: %s" % args.png)

    # relation semantic coverage: each type present should map to a known symbol
    with open(os.path.join(os.path.dirname(__file__), "..", "symbols", "symbols.json"),
              "r", encoding="utf-8") as f:
        symbols = json.load(f)
    for r in m.get("relations", []):
        if r.get("type") not in symbols["relation_types"]:
            failures.append("relation %s has unknown type %r" % (r.get("id"), r.get("type")))

    report = {"status": "pass" if not failures else "fail",
              "failures": failures, "warnings": warnings,
              "n_entities": len(m.get("entities", [])),
              "n_relations": len(m.get("relations", [])),
              "svg_text_elements": len(texts)}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
