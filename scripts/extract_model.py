#!/usr/bin/env python3
"""Extract CANDIDATE entities and relations from a materials inventory.

This is a deterministic scaffold, not the biological answer: it proposes
gene/protein-like tokens and verb-governed relations with their source locator so
the Agent can verify, correct, and complete the model. Candidates are marked
"candidate" and never asserted as confirmed.

Entity tokens: ALL-CAPS / Capitalized tokens with a species prefix or common
suffix, plus bracketed gene symbols. Relation verbs: a controlled vocabulary of
regulation/PTM/binding/transport verbs mapped to relation types.
"""
import argparse
import json
import re
import sys

RELATION_VERBS = {
    "activates": "activates", "activate": "activates", "promotes": "activates",
    "stimulates": "activates", "induces": "activates", "upregulates": "activates",
    "enhances": "activates", "drives": "activates", "triggers": "activates",
    "inhibits": "inhibits", "inhibit": "inhibits", "suppresses": "inhibits",
    "represses": "inhibits", "downregulates": "inhibits", "blocks": "inhibits",
    "antagonizes": "inhibits", "attenuates": "inhibits", "reduces": "inhibits",
    "phosphorylates": "phosphorylates", "phosphorylate": "phosphorylates",
    "dephosphorylates": "modifies",
    "ubiquitinates": "ubiquitinates", "ubiquitylates": "ubiquitinates",
    "acetylates": "acetylates", "methylates": "methylates",
    "binds": "binds", "bind": "binds", "interacts": "binds", "associates": "associates",
    "recruits": "recruits", "recruit": "recruits", "localizes": "transports",
    "translocates": "transports", "transports": "transports", "imports": "transports",
    "activates transcription": "activates",
}
RELATION_RE = re.compile(
    r"\b([A-Za-z0-9\-/]{2,20})\s+(%s)\s+(?:of\s+)?([A-Za-z0-9\-/]{2,20})"
    % "|".join(sorted(set(RELATION_VERBS), key=len, reverse=True)),
    re.IGNORECASE,
)
ENTITY_RE = re.compile(
    r"\b(?:[A-Z][a-z]{0,3})?(?:[A-Z]{2,}[0-9]*|[A-Z][a-z]+[0-9]+)\b"
)
BLACKLIST = {"The", "This", "We", "Our", "In", "And", "For", "With", "Upon", "After",
             "These", "Those", "Their", "Its", "Both", "Figure", "Fig", "Table",
             "Results", "Methods", "Discussion", "Introduction", "However", "Thus",
             "Also", "Not", "Using", "When", "Where", "Which", "While"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("index")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    with open(args.index, "r", encoding="utf-8-sig") as f:
        index = json.load(f)

    entities = {}
    relations = []
    for fentry in index.get("files", []):
        src = fentry.get("path", "")
        for unit in fentry.get("units", []):
            text = unit.get("text", "")
            loc = "§%d" % unit.get("index", 1)
            for m in RELATION_RE.finditer(text):
                a, verb, b = m.group(1), m.group(2), m.group(3)
                if a in BLACKLIST or b in BLACKLIST:
                    continue
                rtype = RELATION_VERBS[verb.lower()]
                relations.append({
                    "from": a, "to": b, "type": rtype,
                    "evidence": {"quote": m.group(0), "locator": loc, "source": src},
                    "candidate": True,
                })
            for m in ENTITY_RE.finditer(text):
                tok = m.group(0)
                if tok in BLACKLIST or len(tok) < 3:
                    continue
                entities.setdefault(tok, {"id": tok, "label": tok, "bio_class": "candidate",
                                          "evidence": {"quote": tok, "locator": loc, "source": src}})

    model = {
        "schema": "source-bound-pathway-figure/1.0",
        "entities": list(entities.values()),
        "relations": relations,
        "groups": [],
        "encoding": {},
        "_note": "candidate scaffold from verb/entity patterns; verify bio_class, compartment, direction, and drop false positives before rendering. Not a case answer.",
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok", "n_entity_candidates": len(model["entities"]),
                      "n_relation_candidates": len(relations), "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
