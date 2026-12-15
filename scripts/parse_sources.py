#!/usr/bin/env python3
"""Parse source materials into a locator-indexed inventory for evidence quoting.

Reads PDF (via pdftotext), Markdown/text, and CSV/TSV files; records sha256,
per-page (or per-section) text, and a concatenated text. Quotes used in the model
must be copied verbatim from this inventory.
"""
import argparse
import csv as _csv
import hashlib
import json
import os
import subprocess
import sys


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_pdf(path):
    p = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True)
    if p.returncode == 0 and p.stdout.strip():
        pages = [pg.strip() for pg in p.stdout.split("\f") if pg.strip()]
        return pages
    return None


def read_table(path):
    """Parse CSV/TSV into {columns, rows}; blank rows are dropped."""
    delim = "," if path.lower().endswith(".csv") else "\t"
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        rows = [r for r in _csv.reader(f, delimiter=delim) if any(c.strip() for c in r)]
    if not rows:
        return None
    return {"columns": rows[0], "rows": rows[1:]}


def read_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        pages = extract_pdf(path)
        return ("pdf", pages, None)
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            with open(path, "r", encoding=enc) as f:
                text = f.read()
            break
        except (UnicodeDecodeError, LookupError):
            continue
    else:
        text = ""
    if ext in (".csv", ".tsv"):
        return ("table", [text], read_table(path))
    # split markdown/text into sections by blank line for locators
    sections = [s.strip() for s in text.split("\n\n") if s.strip()]
    return ("text", sections or [text], None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    files = []
    if os.path.isdir(args.input):
        for root, _, names in os.walk(args.input):
            for n in sorted(names):
                if n.lower().endswith((".pdf", ".md", ".txt", ".csv", ".tsv")):
                    files.append(os.path.join(root, n))
    else:
        files = [args.input]

    index = {"files": [], "combined_text": ""}
    for path in files:
        kind, units, table = read_text(path)
        if units is None:
            units = []
        entry = {
            "path": os.path.abspath(path),
            "sha256": sha256(path),
            "kind": kind,
            "n_units": len(units),
            "units": [{"index": i + 1, "text": u} for i, u in enumerate(units)],
        }
        if table is not None:
            entry["table"] = table
        index["files"].append(entry)
        index["combined_text"] += "\n\n".join(units)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok", "n_files": len(files),
                      "combined_chars": len(index["combined_text"]), "out": args.out},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
