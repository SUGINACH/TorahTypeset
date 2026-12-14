#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2 — validate the Linux recompile of the saved legacy book.tex against the
saved legacy PDF (main/book.pdf, built on Windows with MiKTeX).

Compares, page by page:
  * extracted text (exact equality + similarity ratio)
  * word boxes (count and position deviations, font sizes)
  * rasterised pixels at 60 dpi (fraction of differing pixels)
and writes baseline/recompile-validation.json + a markdown summary.

Usage: stage2_validate_recompile.py <saved.pdf> <recompiled.pdf> <out-dir>
"""
import difflib
import hashlib
import json
import os
import statistics
import subprocess
import sys

import fitz  # PyMuPDF

SAVED, RECOMPILED, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
DPI = 60
POS_TOL = 0.6  # pt


def pdfinfo(p):
    out = subprocess.run(["pdfinfo", p], capture_output=True, text=True).stdout
    d = {}
    for line in out.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            d[k.strip()] = v.strip()
    return d


def pdffonts(p):
    out = subprocess.run(["pdffonts", p], capture_output=True, text=True).stdout
    return [l for l in out.splitlines()[2:] if l.strip()]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


a, b = fitz.open(SAVED), fitz.open(RECOMPILED)
n = min(len(a), len(b))
pages = []
for i in range(n):
    pa, pb = a[i], b[i]
    ta, tb = pa.get_text("text"), pb.get_text("text")
    wa, wb = pa.get_text("words"), pb.get_text("words")
    same_text = ta == tb
    ratio = 1.0 if same_text else difflib.SequenceMatcher(None, ta, tb, autojunk=False).ratio() if abs(len(ta) - len(tb)) < 2000 else 0.0
    m = min(len(wa), len(wb))
    devs = [abs(wa[k][0] - wb[k][0]) + abs(wa[k][1] - wb[k][1]) for k in range(m)]
    moved = sum(1 for d in devs if d > POS_TOL)
    # font sizes / names on the page
    def spans(page):
        out = {}
        for blk in page.get_text("dict")["blocks"]:
            for ln in blk.get("lines", []):
                for sp in ln["spans"]:
                    key = (sp["font"], round(sp["size"], 1))
                    out[key] = out.get(key, 0) + len(sp["text"])
        return out
    sa, sb = spans(pa), spans(pb)
    same_fonts = sa == sb
    pix_a = pa.get_pixmap(dpi=DPI, colorspace=fitz.csGRAY)
    pix_b = pb.get_pixmap(dpi=DPI, colorspace=fitz.csGRAY)
    if pix_a.width == pix_b.width and pix_a.height == pix_b.height:
        ba, bb = pix_a.samples, pix_b.samples
        diff = [abs(x - y) for x, y in zip(ba, bb)]
        frac_diff = sum(1 for d in diff if d > 32) / len(diff)
        mean_abs = sum(diff) / len(diff)
    else:
        frac_diff, mean_abs = None, None
    pages.append({
        "page": i + 1, "text_identical": same_text, "text_similarity": round(ratio, 4),
        "words_saved": len(wa), "words_recompiled": len(wb),
        "words_moved_gt_0.6pt": moved, "max_pos_dev_pt": round(max(devs), 2) if devs else None,
        "font_usage_identical": same_fonts,
        "pixel_frac_diff_gt32": round(frac_diff, 5) if frac_diff is not None else None,
        "pixel_mean_abs_diff": round(mean_abs, 3) if mean_abs is not None else None,
    })

text_same = [p for p in pages if p["text_identical"]]
pix_close = [p for p in pages if p["pixel_frac_diff_gt32"] is not None and p["pixel_frac_diff_gt32"] < 0.002]
moved_pages = [p for p in pages if p["words_moved_gt_0.6pt"] > 0]
fonts_diff = [p for p in pages if not p["font_usage_identical"]]
result = {
    "saved": {"path": SAVED, "sha256": sha256(SAVED), "pages": len(a), "info": pdfinfo(SAVED), "fonts": pdffonts(SAVED)},
    "recompiled": {"path": RECOMPILED, "sha256": sha256(RECOMPILED), "pages": len(b), "info": pdfinfo(RECOMPILED), "fonts": pdffonts(RECOMPILED)},
    "page_count_equal": len(a) == len(b),
    "pages_compared": n,
    "text_identical_pages": len(text_same),
    "pixel_near_identical_pages(<0.2% differing px)": len(pix_close),
    "pages_with_moved_words": len(moved_pages),
    "pages_with_font_usage_difference": len(fonts_diff),
    "max_pixel_frac_diff": max((p["pixel_frac_diff_gt32"] or 0) for p in pages) if pages else None,
    "median_pixel_frac_diff": statistics.median((p["pixel_frac_diff_gt32"] or 0) for p in pages) if pages else None,
    "pages": pages,
}
with open(os.path.join(OUT, "recompile-validation.json"), "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)

L = ["# אימות הידור מחדש של `main/book.tex` מול `main/book.pdf` השמור", ""]
L.append(f"| | שמור (Windows/MiKTeX) | מהודר מחדש (לינוקס, LuaHBTeX 1.24.0) |")
L.append("|---|---|---|")
L.append(f"| עמודים | {len(a)} | {len(b)} |")
L.append(f"| Producer | {result['saved']['info'].get('Producer')} | {result['recompiled']['info'].get('Producer')} |")
L.append(f"| גודל עמוד | {result['saved']['info'].get('Page size')} | {result['recompiled']['info'].get('Page size')} |")
L.append(f"| בתים | {os.path.getsize(SAVED):,} | {os.path.getsize(RECOMPILED):,} |")
L.append(f"| SHA-256 | `{result['saved']['sha256']}` | `{result['recompiled']['sha256']}` |")
L.append("")
L.append(f"עמודים שנבדקו: {n}. טקסט זהה בתו: {len(text_same)}. עמודים עם הבדל פיקסלים < 0.2%: {len(pix_close)}. "
         f"עמודים עם מילים שהזזו מעל 0.6 pt: {len(moved_pages)}. עמודים עם הבדל בשימוש הגופנים: {len(fonts_diff)}. "
         f"חציון שיעור הפיקסלים השונים: {result['median_pixel_frac_diff']}.")
L.append("")
L.append("| עמוד | טקסט זהה | מילים (שמור/מחדש) | מילים שהזזו | סטייה מקסימלית (pt) | גופנים זהים | אחוז פיקסלים שונים |")
L.append("|---|---|---|---|---|---|---|")
for p in pages:
    if not p["text_identical"] or p["pixel_frac_diff_gt32"] >= 0.002 or p["words_moved_gt_0.6pt"]:
        L.append(f"| {p['page']} | {'כן' if p['text_identical'] else 'לא'} | {p['words_saved']}/{p['words_recompiled']} | {p['words_moved_gt_0.6pt']} | {p['max_pos_dev_pt']} | {'כן' if p['font_usage_identical'] else 'לא'} | {p['pixel_frac_diff_gt32']} |")
L.append("")
L.append("(מוצגים רק עמודים שאינם זהים לחלוטין; הנתונים המלאים ב-`recompile-validation.json`.)")
with open(os.path.join(OUT, "recompile-validation.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print(json.dumps({k: v for k, v in result.items() if k != "pages"}, ensure_ascii=False, indent=1))
print("differing pages listed:", sum(1 for p in pages if not p["text_identical"] or p["pixel_frac_diff_gt32"] >= 0.002 or p["words_moved_gt_0.6pt"]))
