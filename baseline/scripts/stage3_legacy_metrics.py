#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 3 — per-page layout metrics, text extraction with coordinates and an
inventory of the vector decorations, for one PDF. Nothing is guessed from the
image: every number comes from the PDF text layer (no OCR) and from the drawing
objects.

Usage: stage3_legacy_metrics.py <pdf> <label> <out-dir>
            [--top=F] [--bottom=F] [--baseline-limit=Y]
  --top / --bottom       fraction of the page height below which a baseline counts
                         as body text (default 0.11) and above which it counts as
                         footer text (default 0.915). Header and footer lines are
                         excluded from the column metrics.
  --baseline-limit=Y     lowest baseline (PDF points) that still lies inside the
                         text block; a column whose last baseline is lower is
                         reported as protruding (overfull column).

Outputs in <out-dir>:
  <label>-pdfinfo.txt        pdfinfo output
  <label>-pdffonts.txt       pdffonts output
  <label>-page-metrics.csv   one row per page
  <label>-lines.csv.gz       every text segment: page, zone, coordinates, size, fonts, text
  <label>-drawings.csv       every vector drawing: page, kind, coordinates, colour
  <label>-elements.csv       layout elements found on each page (titles, siman
                             headings, question boxes, subheads, ornaments)
  <label>-reading-order.txt  page-by-page text in reading order
  <label>-summary.json       book-level aggregates

Zones: header, footer, right / left column, full (a line crossing the gutter),
margin-right / margin-left (text outside the text block, i.e. side notes),
symbol (an isolated ornament glyph). The text-block edges and the gutter are
measured per parity (odd / even page) as the most frequent span edges of the
whole book, not assumed. A text line that the extractor reports as one line but
that contains both body text and a side note is split into separate segments,
so that a side note never widens the measured body line.
"""
import csv
import gzip
import json
import os
import re
import statistics
import subprocess
import sys
from collections import Counter

import fitz

pos = [a for a in sys.argv[1:] if not a.startswith("--")]
if len(pos) < 3:
    sys.exit(__doc__)
PDF, LABEL, OUT = pos[0], pos[1], pos[2]


def opt(name, default):
    for a in sys.argv[1:]:
        if a.startswith(name + "="):
            return float(a.split("=", 1)[1])
    return default


TOP_FRAC, BOTTOM_FRAC = opt("--top", 0.11), opt("--bottom", 0.915)
BASELINE_LIMIT = opt("--baseline-limit", None)
os.makedirs(OUT, exist_ok=True)


def tool(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        return r.stdout + r.stderr
    except Exception as e:  # tool missing
        return f"(unavailable: {e})\n"


with open(os.path.join(OUT, f"{LABEL}-pdfinfo.txt"), "w", encoding="utf-8") as f:
    f.write(tool(["pdfinfo", PDF]))
with open(os.path.join(OUT, f"{LABEL}-pdffonts.txt"), "w", encoding="utf-8") as f:
    f.write(tool(["pdffonts", PDF]))


def pct(values, p):
    return round(values[min(len(values) - 1, int(len(values) * p))], 2) if values else ""


def mode(values, step=0.5):
    """Most frequent value, returned as the mean of all values inside that bin."""
    if not values:
        return None
    bins = Counter(round(v / step) for v in values)
    best = bins.most_common(1)[0][0]
    return round(statistics.mean(v for v in values if round(v / step) == best), 2)


def near(a, b, tol=0.15):
    return abs(a - b) <= tol


NIQ = set(range(0x591, 0x5C8))
GERESH = {0x5F3, 0x2018, 0x2019, 0x201A, 0x201B}
GERSH = {0x5F4, 0x201C, 0x201D, 0x201E, 0x201F}
MAQAF = {0x5BE}
PARENS = set("()[]{}«»")
SIMAN_RE = re.compile(r"^[♦◆●•]*\s*סימן\s*(\S+)")
TEXTY = re.compile(r"[\u05D0-\u05EA0-9A-Za-z]")
BODY_ZONES = ("right", "left", "full")


def classify_drawing(d, H):
    """Name a vector drawing by its geometry."""
    r = d["rect"]
    kinds = "".join(sorted({it[0] for it in d["items"]}))
    fill = d.get("fill")
    lw = d.get("width") or 0
    if kinds == "re" and fill is not None:
        g = fill[0]
        if r.height > 1.5 and r.width > 200 and g < 0.3:
            return "title_frame"
        if r.height > 12 and r.width > 100 and 0.85 < g < 0.98:
            return "question_box"
        if r.width > 200 and r.height > 1.5:
            return "frame"
        return "filled_rect"
    if kinds == "l" and r.height < 1.2:
        if r.y1 < TOP_FRAC * H and r.width > 150:
            return "header_rule"
        if 40 <= r.width <= 45:
            return "siman_rule"
        if 32 <= r.width <= 36:
            return "ornament_rule"
        if 125 <= r.width <= 137 and lw < 0.6:
            return "footnote_rule"
        return "rule"
    if kinds == "l" and len(d["items"]) == 4 and 3 <= r.width <= 7 and fill is not None:
        return "ornament_diamond"
    return "other"


# ---------------------------------------------------------------- pass 1: read
doc = fitz.open(PDF)
raw = []  # per page
for pno, page in enumerate(doc, 1):
    W, H = page.rect.width, page.rect.height
    lines = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            spans = [{"text": s["text"], "bbox": s["bbox"], "size": round(s["size"], 2), "font": s["font"],
                      "flags": s["flags"], "n": len(s["text"].strip()), "by": s["origin"][1]}
                     for s in ln["spans"] if s["text"].strip()]
            if not spans:
                continue
            lines.append({"spans": spans, "baseline": max(s["by"] for s in spans),
                          "rtl": 1 if tuple(ln.get("dir", (1, 0))) == (-1, 0) else 0})
    raw.append({"page": pno, "W": W, "H": H, "lines": lines, "words": page.get_text("words"),
                "span_boxes": [(sp["bbox"], sp["size"]) for ln in lines for sp in ln["spans"]],
                "drawings": [(classify_drawing(d, H), d) for d in page.get_drawings()],
                "images": len(page.get_images()), "links": len(page.get_links()), "rotation": page.rotation})

# ----------------------------- text-block edges and gutter, measured per parity
edges = {}
for parity in ("odd", "even"):
    rx1, lx0, rx0, lx1 = [], [], [], []
    for pg in raw:
        if (pg["page"] % 2 == 1) != (parity == "odd"):
            continue
        for ln in pg["lines"]:
            if not (TOP_FRAC * pg["H"] <= ln["baseline"] <= BOTTOM_FRAC * pg["H"]):
                continue
            for s in ln["spans"]:
                x0, x1 = s["bbox"][0], s["bbox"][2]
                if x1 > pg["W"] / 2:
                    rx1.append(x1)
                    rx0.append(x0)
                else:
                    lx0.append(x0)
                    lx1.append(x1)
    R, L, rc, lc = mode(rx1), mode(lx0), mode(rx0), mode(lx1)
    if None in (R, L, rc, lc):
        edges[parity] = None
    else:
        edges[parity] = {"L": L, "R": R, "rcol_x0": rc, "lcol_x1": lc, "gutter": round(rc - lc, 2),
                         "G": round((rc + lc) / 2, 2), "colw": round((R - L - (rc - lc)) / 2, 2)}


def body_zone(x0, x1, font, e):
    w = x1 - x0
    if w < 12 and "MSAM" in font:
        return "symbol"
    if w > 1.2 * e["colw"] or (x0 < e["G"] - 12 and x1 > e["G"] + 12):
        return "full"
    return "right" if (x0 + x1) / 2 > e["G"] else "left"


def zone_of_box(x0, x1, yc, H, e, font=""):
    if yc < TOP_FRAC * H:
        return "header"
    if yc > BOTTOM_FRAC * H:
        return "footer"
    if x1 >= e["R"] + 6:
        return "margin-right"
    if x0 <= e["L"] - 6:
        return "margin-left"
    return body_zone(x0, x1, font, e)


def make_segment(sp_list, zone, baseline, rtl):
    sizes, fonts = Counter(), Counter()
    for s in sp_list:
        sizes[s["size"]] += s["n"]
        fonts[s["font"]] += s["n"]
    return {"zone": zone, "x0": min(s["bbox"][0] for s in sp_list), "y0": min(s["bbox"][1] for s in sp_list),
            "x1": max(s["bbox"][2] for s in sp_list), "y1": max(s["bbox"][3] for s in sp_list),
            "baseline": baseline, "size": max(sizes, key=sizes.get), "sizes": dict(sizes),
            "font": fonts.most_common(1)[0][0], "fonts": dict(fonts), "flags": sp_list[0]["flags"], "rtl": rtl,
            "first_size": sp_list[0]["size"],
            "first_bold": int("Bold" in sp_list[0]["font"] or bool(sp_list[0]["flags"] & 16)),
            "text": "".join(s["text"] for s in sp_list)}


def build_segments(ln, H, e):
    """Split one extracted line so that every segment lies in a single zone."""
    if e is None:
        return [make_segment(ln["spans"], "body", ln["baseline"], ln["rtl"])]
    groups = []
    for s in ln["spans"]:
        z = zone_of_box(s["bbox"][0], s["bbox"][2], ln["baseline"], H, e, s["font"])
        if groups and groups[-1][0] == z:
            groups[-1][1].append(s)
        else:
            groups.append((z, [s]))
    return [make_segment(g, z, ln["baseline"], ln["rtl"]) for z, g in groups]


# ---------------------------------------------------------------- pass 2: metrics
metric_rows, line_rows, drawing_rows, element_rows, reading = [], [], [], [], []
for pg in raw:
    pno, W, H = pg["page"], pg["W"], pg["H"]
    parity = "odd" if pno % 2 == 1 else "even"
    e = edges[parity]
    segs = [s for ln in pg["lines"] for s in build_segments(ln, H, e)]
    segs.sort(key=lambda s: (s["baseline"], -s["x0"]))
    zc = Counter(s["zone"] for s in segs)

    def visual_lines(ls):
        # segments that share a baseline (within 2bp) belong to one printed line: a line
        # with a small-size span in its middle is extracted as two or more segments
        lines = []
        for s in sorted(ls, key=lambda s: (s["baseline"], s["x0"])):
            if lines and abs(s["baseline"] - lines[-1][0]) <= 2.0:
                lines[-1][1].append(s)
            else:
                lines.append((s["baseline"], [s]))
        return lines

    def col_stats(zone):
        ls = [s for s in segs if s["zone"] == zone]
        if not ls or e is None:
            return {}
        vl = visual_lines(ls)
        ys = [b for b, _ in vl]
        diffs = [b - a for a, b in zip(ys, ys[1:]) if 4 < b - a < 40]
        long_lines = [grp for _, grp in vl if max(s["x1"] for s in grp) - min(s["x0"] for s in grp) > 0.8 * e["colw"]]
        chars = sum(len(s["text"].replace(" ", "")) for s in ls)
        return {"top": round(ys[0], 2), "bottom": round(ys[-1], 2), "n": len(vl), "chars": chars,
                "pitch": round(statistics.median(diffs), 2) if diffs else "",
                "x0": mode([max(grp, key=lambda s: s["x0"])["x0"] for _, grp in vl]) if zone != "full" else mode([s["x0"] for s in ls]),
                "x1": mode([min(grp, key=lambda s: s["x1"])["x1"] for _, grp in vl]) if zone != "full" else mode([s["x1"] for s in ls]),
                "long": len(long_lines),
                "cpl": round(sum(sum(len(s["text"].replace(" ", "")) for s in grp) for grp in long_lines) / len(long_lines), 1) if long_lines else ""}

    Rt, Lf, F = col_stats("right"), col_stats("left"), col_stats("full")
    body = [s for s in segs if s["zone"] in BODY_ZONES]
    margin = len(visual_lines([s for s in segs if s["zone"] in ("margin-right", "margin-left")]))
    overflow = [s for s in body if s["x0"] < e["L"] - 1 or s["x1"] > e["R"] + 1] if e else []

    # word gaps (justification quality) in the body zones only
    gaps, overlaps = [], 0
    if e:
        # the font size of a word is read from the span that contains its centre, so that a
        # bold lead word (its own span) is told apart from the body text of the same line
        boxes = [(b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1, sz) for b, sz in pg["span_boxes"]]
        for zone in BODY_ZONES:
            zw = [w for w in pg["words"] if zone_of_box(w[0], w[2], (w[1] + w[3]) / 2, H, e) == zone]
            zw.sort(key=lambda w: (w[1] + w[3]) / 2)
            clusters = []
            for w in zw:
                yc = (w[1] + w[3]) / 2
                if clusters and abs(yc - clusters[-1]["yc"]) < 3:
                    clusters[-1]["ws"].append(w)
                else:
                    clusters.append({"yc": yc, "ws": [w]})
            for c in clusters:
                c["ws"].sort(key=lambda w: w[0])
                for a, b in zip(c["ws"], c["ws"][1:]):
                    # a word made only of punctuation marks is positioned by the extractor
                    # as a box of its own and would fake a gap; such pairs are not measured
                    if not (TEXTY.search(a[4]) and TEXTY.search(b[4])):
                        continue
                    g = b[0] - a[2]
                    if g >= 0:
                        # in a right-to-left line the bold lead word is the RIGHT-hand word (b)
                        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                        size = next((sz for (x0, y0, x1, y1, sz) in boxes if x0 <= cx <= x1 and y0 <= cy <= y1), 12.0)
                        gaps.append((g, size, near(size, 13.92)))  # third flag: gap after a bold lead word
                    else:
                        overlaps += 1
    # a gap that follows a bold lead word includes the fixed 0.48em space of \torahpar by
    # design; it is reported separately so that it does not hide real justification gaps
    gs = sorted(g for g, _, lead in gaps if not lead)
    rel = sorted(g / sz for g, sz, lead in gaps if not lead)
    lead_gaps = sorted(g for g, _, lead in gaps if lead)

    alltext = "".join(s["text"] for s in body)
    hdr = [s for s in segs if s["zone"] == "header"]
    hdr_text = " | ".join(s["text"].strip() for s in sorted(hdr, key=lambda s: -s["x0"]))
    hdr_halacha = " ".join(s["text"].strip("♦ ") for s in hdr if 10.0 < s["size"] < 11.3)
    hdr_page = " ".join(s["text"].strip() for s in hdr if near(s["size"], 11.5) and "מעט צרי" not in s["text"])
    sizes = Counter()
    for s in segs:
        for sz, n in s["sizes"].items():
            sizes[sz] += n
    size_hist = ";".join(f"{sz}:{n}" for sz, n in sorted(sizes.items(), key=lambda kv: -kv[1]) if n >= 5)

    dkinds = Counter(k for k, _ in pg["drawings"])
    hdr_rule = [d for k, d in pg["drawings"] if k == "header_rule"]
    qbox = [d for k, d in pg["drawings"] if k == "question_box"]
    qbox_lines = 0
    if qbox:
        b = qbox[0]["rect"]
        qbox_lines = len(visual_lines([s for s in body if b.y0 <= s["baseline"] <= b.y1 + 2 and s["x0"] >= b.x0 - 2 and s["x1"] <= b.x1 + 2]))

    # page kind (needed before the elements, to tell index letters from subheads)
    if not segs and not pg["drawings"]:
        kind = "blank"
    elif "title_frame" in dkinds or any(sz >= 30 for sz in sizes):
        kind = "title"
    elif "תוכן העניינים" in hdr_text:
        kind = "toc"
    elif "מפתח" in hdr_text:
        kind = "index"
    else:
        kind = "body"

    # layout elements
    elements = []
    for s in body:
        t = s["text"].strip()
        cx = (s["x0"] + s["x1"]) / 2
        centred = e is not None and (
            (s["zone"] == "right" and abs(cx - (e["rcol_x0"] + e["R"]) / 2) < 12) or
            (s["zone"] == "left" and abs(cx - (e["L"] + e["lcol_x1"]) / 2) < 12))
        k = None
        if near(s["size"], 19):
            k = "part_title"
        elif near(s["size"], 17.5):
            k = "halacha_title"
        elif near(s["size"], 14) and SIMAN_RE.match(t):
            k = "siman_heading"
        elif kind == "index" and near(s["size"], 13, 0.12) and s["first_bold"] and centred:
            k = "index_letter"
        elif near(s["size"], 12.96, 0.1) and s["first_bold"] and centred:
            k = "subhead"
        if k:
            elements.append((round(s["baseline"], 1), k, round(s["x0"], 1), round(s["x1"], 1), t[:120]))
    for k, d in pg["drawings"]:
        r = d["rect"]
        if k == "question_box":
            elements.append((round(r.y0, 1), "question_box", round(r.x0, 1), round(r.x1, 1), f"y1={r.y1:.1f}"))
        elif k == "ornament_rule" and r.x0 < W / 2:
            elements.append((round(r.y0, 1), "ornament", "", "", ""))
    elements.sort()
    for y, k, x0, x1, t in elements:
        element_rows.append([pno, y, k, x0, x1, t])

    features = []
    sim = [t for _, k, _, _, t in elements if k == "siman_heading"]
    if sim:
        features.append("siman_heading:" + sim[0].replace("♦", "").replace("סימן", "").strip())
    if qbox:
        features.append(f"question_box({qbox_lines} lines)")
    if any(k == "ornament" for _, k, _, _, _ in elements):
        features.append("ornament")
    n_sub = sum(1 for el in elements if el[1] == "subhead")
    if n_sub:
        features.append(f"subheads×{n_sub}")
    if margin:
        features.append(f"side_notes×{margin}")
    small = sum(n for sz, n in sizes.items() if near(sz, 10.2))
    if small:
        features.append(f"small_parens:{small}ch")
    leads = sum(1 for s in body if near(s["first_size"], 13.92) and s["first_bold"])
    fn = sum(n for s in segs if s["zone"] in BODY_ZONES for sz, n in s["sizes"].items() if sz <= 9.0 and kind != "index")
    if fn > 0:
        features.append(f"small_text≤9pt:{fn}ch")
    if overflow:
        features.append(f"overflow×{len(overflow)}")
    for k in ("part_title", "halacha_title"):
        if any(el[1] == k for el in elements):
            features.append(k)
    niq = sum(1 for ch in alltext if ord(ch) in NIQ)
    if niq:
        features.append(f"niqqud:{niq}")
    lowest = max([s["baseline"] for s in body] or [0])
    glyph_bottom = max([s["y1"] for s in body] or [0])
    overfull = round(lowest - BASELINE_LIMIT, 2) if (BASELINE_LIMIT and lowest > BASELINE_LIMIT + 0.5) else 0

    imb = round(Rt["bottom"] - Lf["bottom"], 2) if Rt and Lf else ""
    metric_rows.append({
        "page": pno, "parity": parity, "kind": kind, "width": round(W, 2), "height": round(H, 2), "rotation": pg["rotation"],
        "header_text": hdr_text, "header_halacha": hdr_halacha, "header_page_no": hdr_page,
        "header_rule_y": round(hdr_rule[0]["rect"].y0, 2) if hdr_rule else "",
        "header_rule_x0": round(hdr_rule[0]["rect"].x0, 2) if hdr_rule else "",
        "header_rule_x1": round(hdr_rule[0]["rect"].x1, 2) if hdr_rule else "",
        "text_L": e["L"] if e else "", "text_R": e["R"] if e else "", "gutter": e["gutter"] if e else "",
        "col_width": e["colw"] if e else "",
        "right_x0": Rt.get("x0", ""), "right_x1": Rt.get("x1", ""), "right_top": Rt.get("top", ""),
        "right_bottom": Rt.get("bottom", ""), "right_lines": Rt.get("n", 0), "right_pitch": Rt.get("pitch", ""),
        "right_chars": Rt.get("chars", 0), "right_chars_per_long_line": Rt.get("cpl", ""),
        "left_x0": Lf.get("x0", ""), "left_x1": Lf.get("x1", ""), "left_top": Lf.get("top", ""),
        "left_bottom": Lf.get("bottom", ""), "left_lines": Lf.get("n", 0), "left_pitch": Lf.get("pitch", ""),
        "left_chars": Lf.get("chars", 0), "left_chars_per_long_line": Lf.get("cpl", ""),
        "imbalance_pt": imb, "imbalance_lines": round(imb / 16.26, 2) if imb != "" else "",
        "full_lines": F.get("n", 0), "full_top": F.get("top", ""), "full_bottom": F.get("bottom", ""),
        "lowest_baseline": round(lowest, 2), "lowest_glyph_bottom": round(glyph_bottom, 2),
        "bottom_whitespace": round(H - glyph_bottom, 2) if glyph_bottom else "", "overfull_pt": overfull,
        "margin_lines": margin, "header_lines": zc["header"], "total_segments": len(segs),
        "body_chars": len(alltext.replace(" ", "")), "size_hist": size_hist,
        "gaps": len(gs), "gap_median_pt": round(statistics.median(gs), 2) if gs else "",
        "gap_p90_pt": pct(gs, 0.9), "gap_p99_pt": pct(gs, 0.99), "gap_max_pt": round(max(gs), 2) if gs else "",
        "lead_gaps": len(lead_gaps), "lead_gap_median_pt": round(statistics.median(lead_gaps), 2) if lead_gaps else "",
        "gap_median_em": round(statistics.median(rel), 3) if rel else "",
        "gap_over_1em_pct": round(sum(1 for r in rel if r > 1) / len(rel) * 100, 2) if rel else "",
        "overlapping_word_pairs": overlaps, "overflow_lines": len(overflow),
        "niqqud_chars": niq,
        "geresh_like": sum(1 for ch in alltext if ord(ch) in GERESH),
        "gershayim_like": sum(1 for ch in alltext if ord(ch) in GERSH),
        "maqaf_chars": sum(1 for ch in alltext if ord(ch) in MAQAF),
        "hyphen_chars": alltext.count("-"),
        "paren_chars": sum(1 for ch in alltext if ch in PARENS),
        "bold_lead_lines": leads, "subheads": n_sub, "question_box_lines": qbox_lines,
        "drawings": len(pg["drawings"]),
        "drawing_kinds": ";".join(f"{k}×{n}" for k, n in sorted(dkinds.items())),
        "images": pg["images"], "links": pg["links"], "features": " ".join(features),
    })

    for i, s in enumerate(segs, 1):
        line_rows.append([pno, s["zone"], i, round(s["x0"], 2), round(s["y0"], 2), round(s["x1"], 2), round(s["y1"], 2),
                          round(s["baseline"], 2), round(s["x1"] - s["x0"], 2), s["size"],
                          ";".join(f"{sz}:{n}" for sz, n in sorted(s["sizes"].items(), key=lambda kv: -kv[1])),
                          s["font"], ";".join(s["fonts"]), s["flags"], s["rtl"], s["text"]])
    for k, d in pg["drawings"]:
        r = d["rect"]
        fill, color = d.get("fill"), d.get("color")
        drawing_rows.append([pno, k, round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2), round(r.width, 2),
                             round(r.height, 2), "" if fill is None else ",".join(str(round(c * 255)) for c in fill),
                             "" if color is None else ",".join(str(round(c * 255)) for c in color), round(d.get("width") or 0, 3)])

    # reading order: header, then band by band (right column, its margin notes, left column, its notes)
    out = [f"=== page {pno} | {parity} | {kind} | header: {hdr_text}"]
    out += [f"[header] y={s['baseline']:.1f} x={s['x0']:.1f}-{s['x1']:.1f} {s['text'].strip()}"
            for s in sorted(hdr, key=lambda s: -s["x0"] if s["rtl"] else s["x0"])]
    rest = sorted((s for s in segs if s["zone"] not in ("header", "footer", "symbol")), key=lambda s: s["baseline"])
    bands, cur = [], []
    for s in rest:
        if s["zone"] == "full":
            if cur:
                bands.append(cur)
                cur = []
            bands.append([s])
        else:
            cur.append(s)
    if cur:
        bands.append(cur)
    for band in bands:
        if band[0]["zone"] == "full":
            s = band[0]
            out.append(f"[full] y={s['baseline']:.1f} x={s['x0']:.1f}-{s['x1']:.1f} sz={s['size']:.2f} {s['text'].strip()}")
            continue
        for zone in ("margin-right", "right", "left", "margin-left"):
            for s in sorted((x for x in band if x["zone"] == zone), key=lambda x: x["baseline"]):
                out.append(f"[{zone}] y={s['baseline']:.1f} x={s['x0']:.1f}-{s['x1']:.1f} sz={s['size']:.2f} {s['text'].strip()}")
    out.append("")
    reading.append("\n".join(out))

# ---------------------------------------------------------------- write outputs
with open(os.path.join(OUT, f"{LABEL}-page-metrics.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(metric_rows[0].keys()))
    w.writeheader()
    w.writerows(metric_rows)
with gzip.open(os.path.join(OUT, f"{LABEL}-lines.csv.gz"), "wt", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["page", "zone", "seq", "x0", "y0", "x1", "y1", "baseline", "width", "size", "sizes", "font", "fonts", "flags", "rtl", "text"])
    w.writerows(line_rows)
with open(os.path.join(OUT, f"{LABEL}-drawings.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["page", "kind", "x0", "y0", "x1", "y1", "w", "h", "fill_rgb", "stroke_rgb", "line_width"])
    w.writerows(drawing_rows)
with open(os.path.join(OUT, f"{LABEL}-elements.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["page", "baseline_y", "kind", "x0", "x1", "text"])
    w.writerows(element_rows)
with open(os.path.join(OUT, f"{LABEL}-reading-order.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(reading))


def med(key, rows):
    vals = [r[key] for r in rows if r[key] not in ("", None)]
    return round(statistics.median(vals), 2) if vals else None


def q90(key, rows):
    vals = sorted(abs(r[key]) for r in rows if r[key] not in ("", None))
    return round(vals[int(0.9 * (len(vals) - 1))], 2) if vals else None


body_rows = [r for r in metric_rows if r["kind"] == "body"]
end_rows = [r for r in body_rows if "ornament" in r["features"]]
cont_rows = [r for r in body_rows if "ornament" not in r["features"]]
elem_count = Counter(k for row in element_rows for k in [row[2]])
summary = {
    "pdf": PDF, "label": LABEL, "pages": len(metric_rows),
    "kinds": dict(Counter(r["kind"] for r in metric_rows)),
    "page_size": {"w": metric_rows[0]["width"], "h": metric_rows[0]["height"]},
    "text_edges": edges,
    "header_rule": {"y": med("header_rule_y", metric_rows),
                    "x0_odd": med("header_rule_x0", [r for r in metric_rows if r["parity"] == "odd"]),
                    "x1_odd": med("header_rule_x1", [r for r in metric_rows if r["parity"] == "odd"]),
                    "x0_even": med("header_rule_x0", [r for r in metric_rows if r["parity"] == "even"]),
                    "x1_even": med("header_rule_x1", [r for r in metric_rows if r["parity"] == "even"])},
    "body": {
        "pages": len(body_rows),
        "right_top": med("right_top", body_rows), "right_bottom": med("right_bottom", body_rows),
        "right_bottom_max": max((r["right_bottom"] for r in body_rows if r["right_bottom"] != ""), default=None),
        "left_top": med("left_top", body_rows), "left_bottom": med("left_bottom", body_rows),
        "left_bottom_max": max((r["left_bottom"] for r in body_rows if r["left_bottom"] != ""), default=None),
        "right_pitch": med("right_pitch", body_rows), "left_pitch": med("left_pitch", body_rows),
        "right_lines_median": med("right_lines", body_rows), "left_lines_median": med("left_lines", body_rows),
        "right_lines_max": max((r["right_lines"] for r in body_rows), default=None),
        "left_lines_max": max((r["left_lines"] for r in body_rows), default=None),
        "imbalance_pt_median_all": med("imbalance_pt", body_rows),
        "siman_end_pages": {"n": len(end_rows), "imbalance_pt_median": med("imbalance_pt", end_rows), "imbalance_pt_p90_abs": q90("imbalance_pt", end_rows)},
        "continuation_pages": {"n": len(cont_rows), "imbalance_pt_median": med("imbalance_pt", cont_rows), "imbalance_pt_p90_abs": q90("imbalance_pt", cont_rows)},
        "pages_single_column": sum(1 for r in body_rows if r["left_lines"] == 0 and r["right_lines"] > 0),
        "pages_with_overflow": sum(1 for r in body_rows if r["overflow_lines"]),
        "pages_overfull_column": sum(1 for r in body_rows if r["overfull_pt"]),
        "overfull_pt_max": max((r["overfull_pt"] for r in body_rows), default=None),
        "lowest_glyph_bottom_max": max((r["lowest_glyph_bottom"] for r in body_rows if r["lowest_glyph_bottom"] != ""), default=None),
        "bottom_whitespace_min": min((r["bottom_whitespace"] for r in body_rows if r["bottom_whitespace"] != ""), default=None),
        "gap_median_pt": med("gap_median_pt", body_rows), "gap_p90_pt": med("gap_p90_pt", body_rows),
        "gap_p99_pt": med("gap_p99_pt", body_rows),
        "gap_max_pt": max((r["gap_max_pt"] for r in body_rows if r["gap_max_pt"] != ""), default=None),
        "lead_gap_median_pt": med("lead_gap_median_pt", body_rows),
        "gap_over_1em_pct_median": med("gap_over_1em_pct", body_rows),
        "gap_over_1em_pct_max": max((r["gap_over_1em_pct"] for r in body_rows if r["gap_over_1em_pct"] != ""), default=None),
        "chars_per_long_line_right": med("right_chars_per_long_line", body_rows),
        "chars_per_long_line_left": med("left_chars_per_long_line", body_rows),
    },
    "elements": dict(elem_count),
    "totals": {
        "side_note_lines": sum(r["margin_lines"] for r in metric_rows),
        "bold_lead_lines": sum(r["bold_lead_lines"] for r in metric_rows),
        "niqqud_chars": sum(r["niqqud_chars"] for r in metric_rows),
        "geresh_like": sum(r["geresh_like"] for r in metric_rows),
        "gershayim_like": sum(r["gershayim_like"] for r in metric_rows),
        "maqaf_chars": sum(r["maqaf_chars"] for r in metric_rows),
        "hyphen_chars": sum(r["hyphen_chars"] for r in metric_rows),
        "paren_chars": sum(r["paren_chars"] for r in metric_rows),
        "pages_with_footnote_rule": sum(1 for r in metric_rows if "footnote_rule" in r["drawing_kinds"]),
        "pages_with_small_text_le_9pt": sum(1 for r in metric_rows if "small_text" in r["features"]),
    },
}
with open(os.path.join(OUT, f"{LABEL}-summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))
