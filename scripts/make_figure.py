#!/usr/bin/env python3
"""Render a source-bound pathway model.json into an editable SVG + vector PDF +
300-dpi PNG using matplotlib only (no external converter).

Layout is deterministic and compartment-aware: extracellular at top, a membrane
band, cytosol/organelle in the middle, and the nucleus at the bottom. Entities
carry their bio_class shape; relations carry their semantic end marker
(arrow=activation, bar=inhibition, none=binding, labelled arrows for PTM/
recruitment/transport). Data encodings (node fill, edge width) are computed from
the declared domain/colors/range and reported. SVG keeps text editable
(fonttype none) and every artist is tagged with its model id via gid.

Exit non-zero on hard failure. Writes the figure files plus a layout report.
"""
import argparse
import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (Circle, Ellipse, FancyArrowPatch, FancyBboxPatch,
                                Rectangle, RegularPolygon)
from matplotlib.lines import Line2D

plt.rcParams["svg.fonttype"] = "none"      # keep text as editable <text>
plt.rcParams["pdf.fonttype"] = 42          # keep text selectable in PDF
plt.rcParams["font.family"] = "DejaVu Sans"


def load(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def value_to_color(value, domain, colors, missing):
    if value is None:
        return missing
    if domain[0] == domain[1]:
        return colors[-1]
    t = (value - domain[0]) / (domain[1] - domain[0])
    t = max(0.0, min(1.0, t))
    if len(colors) == 2:
        c0, c1 = colors
        # simple linear RGB interpolation
        c0 = _hex(c0); c1 = _hex(c1)
        return "#%02X%02X%02X" % tuple(round(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
    # 3-color with midpoint
    mid = 0.5
    if t <= mid:
        tt = t / mid
        c0, c1 = _hex(colors[0]), _hex(colors[1])
        return "#%02X%02X%02X" % tuple(round(c0[i] + (c1[i] - c0[i]) * tt) for i in range(3))
    tt = (t - mid) / (1 - mid)
    c0, c1 = _hex(colors[1]), _hex(colors[2])
    return "#%02X%02X%02X" % tuple(round(c0[i] + (c1[i] - c0[i]) * tt) for i in range(3))


def _hex(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def edge_width(value, domain, rng, default):
    if value is None:
        return default
    if domain[0] == domain[1]:
        return rng[0]
    t = (value - domain[0]) / (domain[1] - domain[0])
    t = max(0.0, min(1.0, t))
    return rng[0] + t * (rng[1] - rng[0])


def entity_color(entity, encoding, symbols, warnings):
    cls = entity.get("bio_class", "protein")
    base = symbols["entity_shapes"].get(cls, {}).get("color", "#EDEDED")
    enc = (encoding or {}).get("node_fill")
    if not enc:
        return base
    if "value" not in entity:
        return enc.get("missing", base)
    v = entity["value"]
    if v is None:
        return enc.get("missing", base)
    if v < enc["domain"][0] or v > enc["domain"][1]:
        warnings.append("value_outside_domain: %s=%s domain=%s" % (entity.get("id"), v, enc["domain"]))
    return value_to_color(v, enc["domain"], enc["colors"], enc.get("missing", base))


def entity_shape(cls, x, y, w, h, color, membrane_spanning=False):
    st = {"gene": "ellipse", "protein": "roundrect", "receptor": "roundrect",
          "complex": "hexagon", "family": "dashed_roundrect", "small_molecule": "circle",
          "cell": "big_roundrect", "process": "dashed_ellipse",
          "compartment": "band"}.get(cls, "roundrect")
    if st == "ellipse":
        return Ellipse((x, y), w, h, facecolor=color, edgecolor="#333333", lw=1.2, zorder=3)
    if st == "hexagon":
        return RegularPolygon((x, y), 6, radius=max(w, h) * 0.75, facecolor=color, edgecolor="#333333", lw=1.2, zorder=3)
    if st == "circle":
        return Circle((x, y), radius=max(w, h) * 0.6, facecolor=color, edgecolor="#333333", lw=1.2, zorder=3)
    if st == "dashed_roundrect":
        return FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.008",
                              facecolor=color, edgecolor="#555555", lw=1.2, linestyle="--", zorder=3)
    if st == "dashed_ellipse":
        return Ellipse((x, y), w, h, facecolor="none", edgecolor="#555555", lw=1.2, linestyle="--", zorder=3)
    return FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.008",
                          facecolor=color, edgecolor="#333333", lw=1.2, zorder=3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("-o", "--out", required=True, help="base path, writes .svg/.pdf/.png")
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    model = load(args.model)
    with open(os.path.join(os.path.dirname(__file__), "..", "symbols", "symbols.json"),
              "r", encoding="utf-8") as f:
        symbols = json.load(f)

    entities = {e["id"]: e for e in model.get("entities", [])}
    relations = model.get("relations", [])
    groups = model.get("groups", [])
    encoding = model.get("encoding", {})
    warnings = []

    ranks = symbols["compartment_ranks"]
    comp_of = {}
    for g in groups:
        kind = g.get("kind", "")
        if kind in ("extracellular", "membrane", "cytoplasm", "cytosol", "organelle", "nucleus", "cell", "tissue"):
            for m in g.get("members", []):
                comp_of[m] = kind
    for e in model.get("entities", []):
        if e.get("compartment"):
            comp_of.setdefault(e["id"], e["compartment"])

    # compartment band geometry (fractional, y grows downward)
    band = {"extracellular": (0.88, 1.0), "membrane": (0.66, 0.72),
            "cytoplasm": (0.36, 0.62), "cytosol": (0.36, 0.62),
            "organelle": (0.40, 0.58), "nucleus": (0.10, 0.30)}
    band_y = {k: (v[0] + v[1]) / 2 for k, v in band.items()}

    # assign x positions: group entities by compartment, spread within band
    by_comp = {}
    for e in model.get("entities", []):
        comp = comp_of.get(e["id"], e.get("compartment", "cytoplasm"))
        by_comp.setdefault(comp, []).append(e)

    pos = {}
    for comp, ents in by_comp.items():
        n = len(ents)
        y = band_y.get(comp, 0.5)
        for i, e in enumerate(ents):
            x = 0.5 if n == 1 else 0.08 + 0.84 * i / (n - 1)
            if e.get("membrane_spanning"):
                y = band_y.get("membrane", 0.69)
            pos[e["id"]] = (x, y)

    fig, ax = plt.subplots(figsize=(12, 8))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    # compartments
    for g in groups:
        kind = g.get("kind")
        if kind == "membrane":
            ax.add_patch(Rectangle((0.02, 0.66), 0.96, 0.06, facecolor="#E8E8E8",
                                   edgecolor="#999999", lw=0.8, zorder=0, gid=g.get("id", "membrane")))
            ax.text(0.04, 0.675, g.get("label", kind), fontsize=9, color="#555555",
                    va="center", ha="left", zorder=1, gid=g.get("id", "membrane") + "-label")
        elif kind == "nucleus":
            ax.add_patch(FancyBboxPatch((0.06, 0.10), 0.88, 0.20, boxstyle="round,pad=0.012",
                                        facecolor="none", edgecolor="#888888", lw=1.2, zorder=0,
                                        gid=g.get("id", "nucleus")))
            ax.text(0.08, 0.28, g.get("label", kind), fontsize=9, color="#555555",
                    va="center", ha="left", zorder=1, gid=g.get("id", "nucleus") + "-label")
        elif kind == "extracellular":
            ax.text(0.04, 0.95, g.get("label", kind), fontsize=9, color="#555555",
                    va="center", ha="left", zorder=1)
        else:
            ax.text(0.04, 0.56, g.get("label", kind), fontsize=9, color="#555555",
                    va="center", ha="left", zorder=1)

    # entities
    entity_w, entity_h = 0.08, 0.038
    for e in model.get("entities", []):
        eid = e["id"]
        x, y = pos.get(eid, (0.5, 0.5))
        eh = entity_h
        if e.get("membrane_spanning"):
            eh = 0.13  # tall enough to visibly cross the membrane band
        color = entity_color(e, encoding, symbols, warnings)
        patch = entity_shape(e.get("bio_class", "protein"), x, y, entity_w, eh, color)
        patch.set_gid(eid)
        ax.add_patch(patch)
        label = e.get("label", eid)
        ax.text(x, y, label, ha="center", va="center", fontsize=8, zorder=4, gid=eid + "-label")

    # relations
    rel_styles = symbols["relation_types"]
    for r in relations:
        rid = r.get("id", "")
        frm, to = pos.get(r.get("from")), pos.get(r.get("to"))
        if frm is None or to is None:
            warnings.append("relation_missing_endpoint: %s" % rid)
            continue
        rt = r.get("type", "activates")
        style = rel_styles.get(rt, rel_styles["activates"])
        direct = r.get("direct", True)
        direction = r.get("direction", "forward")
        dashed = (direction == "unknown") or (not direct)
        width = edge_width(r.get("value"), (encoding.get("edge_width") or {}).get("domain", [0, 1]),
                           (encoding.get("edge_width") or {}).get("range", [1.0, 4.0]), 1.6)
        ls = "--" if dashed else "-"
        label = r.get("label", style["default_label"])
        (x1, y1), (x2, y2) = frm, to
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1e-6
        ux, uy = dx / L, dy / L
        # shrink both ends to the node edge so the arrowhead/bar is visible
        hw, hh = entity_w / 2 + 0.006, entity_h / 2 + 0.006
        def edge_t(hw, hh, ux, uy):
            tx = hw / abs(ux) if abs(ux) > 1e-9 else 1e9
            ty = hh / abs(uy) if abs(uy) > 1e-9 else 1e9
            return min(tx, ty)
        t1 = edge_t(hw, entity_h / 2 + 0.006, ux, uy)
        t2 = edge_t(hw, entity_h / 2 + 0.006, ux, uy)
        sx, sy = x1 + ux * t1, y1 + uy * t1
        ex, ey = x2 - ux * t2, y2 - uy * t2
        if style["end_marker"] == "bar":
            ax.add_line(Line2D([sx, ex], [sy, ey], color="#333333", lw=width, linestyle=ls, zorder=2, gid=rid))
            px, py = -uy, ux
            bar = 0.02
            ax.add_line(Line2D([ex - px * bar, ex + px * bar], [ey - py * bar, ey + py * bar],
                               color="#333333", lw=width * 3.0, zorder=2, gid=rid + "-bar"))
        else:
            arrow = "-" if style["end_marker"] == "none" else "-|>"
            arr = FancyArrowPatch((sx, sy), (ex, ey), arrowstyle=arrow, mutation_scale=18,
                                  color="#333333", lw=width, linestyle=ls, zorder=2,
                                  shrinkA=0, shrinkB=0)
            arr.set_gid(rid)
            ax.add_patch(arr)
        if label:
            mx, my = (sx + ex) / 2, (sy + ey) / 2 + 0.014
            ax.text(mx, my, label, fontsize=7, ha="center", va="bottom", color="#B00000", zorder=5, gid=rid + "-label")

    # legend
    legend_items = []
    used = {r.get("type") for r in relations}
    for t in sorted(used):
        style = rel_styles.get(t, {})
        legend_items.append("%s: %s" % (t, style.get("default_label", "") or style.get("kind", t)))
    legend_items.append("dashed = indirect/unknown")
    if encoding.get("node_fill"):
        e = encoding["node_fill"]
        legend_items.append("%s: %s → %s" % (e.get("label", "node color"), e.get("colors", [""])[0], e.get("colors", [""])[-1]))
    if encoding.get("edge_width"):
        e = encoding["edge_width"]
        legend_items.append("%s: width %.1f → %.1f" % (e.get("label", "edge width"), e.get("range", [1, 4])[0], e.get("range", [1, 4])[1]))
    if legend_items:
        ax.text(0.68, 0.86, "\n".join(legend_items), fontsize=7, va="top", ha="left",
                color="#333333", zorder=6, gid="legend",
                bbox=dict(boxstyle="round,pad=0.3", fc="#FAFAFA", ec="#BBBBBB", lw=0.6))

    fig.tight_layout()
    base = args.out
    svg = base if base.endswith(".svg") else base + ".svg"
    pdf = base[:-4] + ".pdf" if base.endswith(".svg") else base + ".pdf"
    png = base[:-4] + "_300dpi.png" if base.endswith(".svg") else base + "_300dpi.png"
    fig.savefig(svg, format="svg")
    fig.savefig(pdf, format="pdf")
    fig.savefig(png, format="png", dpi=300)
    plt.close(fig)

    report = {
        "status": "ok", "svg": svg, "pdf": pdf, "png": png,
        "n_entities": len(model.get("entities", [])),
        "n_relations": len(relations),
        "n_groups": len(groups),
        "warnings": warnings,
        "svg_bytes": os.path.getsize(svg),
        "pdf_bytes": os.path.getsize(pdf),
        "png_bytes": os.path.getsize(png),
    }
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps({"status": "ok", "svg": svg, "pdf": pdf, "png": png,
                      "n_entities": report["n_entities"], "n_relations": report["n_relations"],
                      "warnings": warnings}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
