#!/usr/bin/env python3
"""End-to-end smoke test on the bundled synthetic example.

Runs parse -> extract -> model_check -> make_figure -> verify -> write_result and
exits non-zero if any hard step fails. Uses only the bundled synthetic fixture,
never a real case.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EX = os.path.join(ROOT, "examples", "synthetic-rtk")
PY = sys.executable


def run(args):
    p = subprocess.run([PY] + args, capture_output=True, text=True)
    if p.returncode != 0:
        print("FAILED:", " ".join(args))
        print(p.stdout[-1500:])
        print(p.stderr[-1500:])
        sys.exit(1)
    return p.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=None, help="writable scratch dir (else system temp)")
    args = ap.parse_args()
    tmp = args.work or tempfile.mkdtemp(prefix="pathway-smoke-")
    os.makedirs(tmp, exist_ok=True)
    # fake source material
    src = os.path.join(tmp, "source.txt")
    with open(src, "w", encoding="utf-8") as f:
        f.write("EGF binds EGFR.\n\nEGFR phosphorylates RAS. RAS activates MAPK.\n\n"
                "MAPK phosphorylates TF. TF activates TARGET.\n\n"
                "TARGET drives FBK expression. FBK inhibits EGFR.\n")
    # fake case
    case = os.path.join(tmp, "case.json")
    with open(case, "w", encoding="utf-8") as f:
        json.dump({"case_id": "smoke-case",
                   "output_contract": {"editable_svg": "figure.svg", "png": "figure_300dpi.png",
                                       "pdf": "figure.pdf", "entity_relation_table": "object"}}, f)

    run([os.path.join(HERE, "parse_sources.py"), "--input", src,
         "--out", os.path.join(tmp, "index.json")])
    run([os.path.join(HERE, "extract_model.py"), os.path.join(tmp, "index.json"),
         "--out", os.path.join(tmp, "model.json")])
    run([os.path.join(HERE, "model_check.py"), os.path.join(EX, "model.json")])
    run([os.path.join(HERE, "make_figure.py"), os.path.join(EX, "model.json"),
         "-o", os.path.join(tmp, "figure.svg"), "--report", os.path.join(tmp, "layout.json")])
    run([os.path.join(HERE, "verify_figure.py"), os.path.join(EX, "model.json"),
         os.path.join(tmp, "figure.svg"), "--pdf", os.path.join(tmp, "figure.pdf"),
         "--png", os.path.join(tmp, "figure_300dpi.png"), "--out", os.path.join(tmp, "verify.json")])
    run([os.path.join(HERE, "write_result.py"), "--case", case, "--model", os.path.join(EX, "model.json"),
         "--layout", os.path.join(tmp, "layout.json"), "--verify", os.path.join(tmp, "verify.json"),
         "--svg", os.path.join(tmp, "figure.svg"), "--pdf", os.path.join(tmp, "figure.pdf"),
         "--png", os.path.join(tmp, "figure_300dpi.png"), "--status", "complete",
         "-o", os.path.join(tmp, "result.json")])
    with open(os.path.join(tmp, "result.json"), "r", encoding="utf-8") as f:
        result = json.load(f)
    assert result["case_id"] == "smoke-case", result["case_id"]
    assert result["status"] == "complete", result["status"]
    for fld in ("editable_svg", "png", "pdf", "entity_relation_table"):
        assert fld in result, fld
    print(json.dumps({"status": "ok", "smoke": "pass",
                      "result_keys": sorted(result.keys())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
