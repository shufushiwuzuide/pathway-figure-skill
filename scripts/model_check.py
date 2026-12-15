#!/usr/bin/env python3
"""Validate a source-bound pathway model.json before rendering.

Errors (exit non-zero) are structural/biological contradictions that must be
fixed. Warnings are legitimate states (unknown direction, candidate class,
value outside domain) that must be preserved, not fabricated away.
"""
import argparse
import json
import sys

SCHEMA = "source-bound-pathway-figure/1.0"
BIO_CLASSES = {"gene", "protein", "receptor", "complex", "family", "small_molecule",
               "cell", "process", "compartment", "candidate"}
REL_TYPES = {"activates", "inhibits", "binds", "phosphorylates", "ubiquitinates",
             "acetylates", "methylates", "modifies", "recruits", "transports",
             "associates", "unknown"}
GROUP_KINDS = {"extracellular", "membrane", "cytoplasm", "cytosol", "organelle",
               "nucleus", "cell", "tissue", "complex"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    with open(args.model, "r", encoding="utf-8-sig") as f:
        m = json.load(f)

    errors, warnings = [], []
    if m.get("schema") != SCHEMA:
        errors.append("schema must be %s" % SCHEMA)

    ents = m.get("entities", [])
    if not ents:
        errors.append("no entities")
    ids = {}
    for e in ents:
        eid = e.get("id")
        if not eid:
            errors.append("entity missing id")
            continue
        ids[eid] = e
        if not e.get("label"):
            errors.append("%s: missing label" % eid)
        if e.get("bio_class") not in BIO_CLASSES:
            errors.append("%s: invalid bio_class %r" % (eid, e.get("bio_class")))
        if e.get("bio_class") == "candidate":
            warnings.append("%s: candidate class not resolved" % eid)
        ev = e.get("evidence")
        if not (isinstance(ev, dict) and ev.get("quote") and ev.get("locator") and ev.get("source")):
            errors.append("%s: entity missing evidence quote/locator/source" % eid)
        if "value" in e and not e.get("data_evidence"):
            warnings.append("%s: value present without data_evidence" % eid)

    rels = m.get("relations", [])
    for r in rels:
        rid = r.get("id", "?")
        if not r.get("from") or r.get("from") not in ids:
            errors.append("%s: relation from %r not an entity" % (rid, r.get("from")))
        if not r.get("to") or r.get("to") not in ids:
            errors.append("%s: relation to %r not an entity" % (rid, r.get("to")))
        if r.get("type") not in REL_TYPES:
            errors.append("%s: invalid relation type %r" % (rid, r.get("type")))
        if r.get("direction") == "unknown":
            warnings.append("%s: direction unknown" % rid)
        if r.get("direct") is False:
            warnings.append("%s: indirect evidence" % rid)
        ev = r.get("evidence")
        if not (isinstance(ev, dict) and ev.get("quote") and ev.get("locator") and ev.get("source")):
            errors.append("%s: relation missing evidence" % rid)

    membrane_members = set()
    for g in m.get("groups", []):
        gid = g.get("id", "?")
        if g.get("kind") not in GROUP_KINDS:
            errors.append("%s: invalid group kind %r" % (gid, g.get("kind")))
        for mem in g.get("members", []):
            if mem not in ids:
                errors.append("%s: member %r not an entity" % (gid, mem))
            if g.get("kind") == "membrane":
                membrane_members.add(mem)
    for e in ents:
        if e.get("membrane_spanning") and e["id"] not in membrane_members and e.get("compartment") != "membrane":
            errors.append("%s: membrane_spanning but not in membrane group/compartment" % e["id"])

    enc = m.get("encoding", {})
    for ch in ("node_fill", "edge_width", "node_size"):
        if ch in enc:
            c = enc[ch]
            if ch == "node_fill":
                if not c.get("colors") or len(c["colors"]) not in (2, 3):
                    errors.append("encoding.node_fill.colors must be 2 or 3 colors")
            if ch in ("edge_width", "node_size") and "range" in c:
                if len(c["range"]) != 2 or c["range"][0] > c["range"][1]:
                    errors.append("encoding.%s.range must be [min, max]" % ch)
            if "domain" in c and c["domain"][0] > c["domain"][1]:
                errors.append("encoding.%s.domain inverted" % ch)

    for c in m.get("charts", []):
        cid = c.get("id", "?")
        if c.get("candidate"):
            warnings.append("%s: chart candidate not resolved" % cid)
        if c.get("type") not in ("bar", "line", "scatter"):
            errors.append("%s: invalid chart type %r" % (cid, c.get("type")))
        de = c.get("data_evidence")
        if not (isinstance(de, dict) and de.get("source")):
            errors.append("%s: chart missing data_evidence source" % cid)
        series = c.get("series", [])
        if not series:
            errors.append("%s: chart has no series" % cid)
        n = None
        for s in series:
            if c.get("type") in ("bar", "line"):
                v = s.get("values")
                if not isinstance(v, list) or not v:
                    errors.append("%s: series %r has no values" % (cid, s.get("name")))
                    continue
                if n is None:
                    n = len(v)
                elif len(v) != n:
                    errors.append("%s: series length mismatch" % cid)
            else:  # scatter
                x, y = s.get("x"), s.get("y")
                if not isinstance(x, list) or not isinstance(y, list) or not x or len(x) != len(y):
                    errors.append("%s: scatter series %r needs equal non-empty x/y" % (cid, s.get("name")))

    report = {"status": "pass" if not errors else "fail",
              "n_errors": len(errors), "n_warnings": len(warnings),
              "errors": errors, "warnings": warnings}
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
