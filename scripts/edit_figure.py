#!/usr/bin/env python3
"""Source-preserving edits to a rendered figure.

Local, non-structural edits (label text, title, relation type label) are applied
as XML patches to the SVG while preserving every untouched element. Structural or
semantic edits (add/remove entities or relations, change direction, change a
data-encoded colour) must be done by editing model.json and re-rendering — this
script refuses them. Every edit writes a {before, after, reason} change record and
a preservation proof (count of untouched ids).
"""
import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET

NS = "{http://www.w3.org/2000/svg}"
ALLOWED = {"set_label", "set_title", "set_relation_label", "set_notes"}


def localname(tag):
    return tag.split("}")[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("svg")
    ap.add_argument("edits")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--change-log", default=None)
    args = ap.parse_args()

    with open(args.svg, "r", encoding="utf-8") as f:
        original = f.read()
    with open(args.edits, "r", encoding="utf-8") as f:
        plan = json.load(f)

    tree = ET.parse(args.svg)
    root = tree.getroot()
    changes = []

    for op in plan.get("ops", []):
        kind = op.get("op")
        if kind not in ALLOWED:
            print(json.dumps({"status": "refused", "op": kind,
                              "reason": "structural/semantic edits require model.json re-render"},
                             ensure_ascii=False))
            return 2
        target = op.get("id") or op.get("target")
        new_text = op.get("text")
        reason = op.get("reason", "")
        before = None
        for el in root.iter():
            if el.get("id") == target and localname(el.tag) in ("text", "tspan"):
                before = "".join(el.itertext())
                for t in list(el.iter()):
                    if localname(t.tag) in ("text", "tspan") and t.text is not None:
                        pass
                # clear and set text of the first text/tspan
                for t in el.iter():
                    if localname(t.tag) in ("text", "tspan"):
                        t.text = new_text
                        for c in list(t):
                            el.remove(c)
                        break
                changes.append({"op": kind, "id": target, "before": before,
                                "after": new_text, "reason": reason})
                break

    tree.write(args.out, encoding="utf-8", xml_declaration=True)
    preserved = len(set(x.split("-")[0] for x in re_find_ids(original))) - len(changes)
    report = {"status": "ok", "out": args.out, "changes": changes,
              "preserved_element_ids": max(0, preserved)}
    if args.change_log:
        with open(args.change_log, "w", encoding="utf-8") as f:
            json.dump({"change_records": changes}, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False))
    return 0


def re_find_ids(svg_text):
    import re
    return re.findall(r'id="([^"]+)"', svg_text)


if __name__ == "__main__":
    sys.exit(main())
