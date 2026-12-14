#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2 — font manifests.

  font-manifest.csv            every font file committed in main / 2 / 2.0.0RED
                               (hash, internal names, glyph count, coverage)
  pdf-fonts.csv                fonts embedded in the saved and rebuilt PDFs
  red-pdf-embedded-fonts.csv   the fonts actually embedded in the RED PDF
                               (extracted and identified against the repo fonts)

Usage: stage2_font_manifest.py <wt-main> <wt-2> <wt-red> <baseline-out>
"""
import csv
import hashlib
import json
import os
import subprocess
import sys

import fitz
from fontTools.ttLib import TTFont

WT_MAIN, WT_2, WT_RED, OUT = sys.argv[1:5]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def names(font):
    n = font["name"]
    out = {}
    for key, nid in (("family", 1), ("full", 4), ("ps", 6)):
        r = n.getDebugName(nid) or ""
        out[key] = r
    return out


def coverage(cmap):
    return {
        "hebrew_letters": sum(1 for c in range(0x05D0, 0x05EB) if c in cmap),
        "niqqud": sum(1 for c in list(range(0x05B0, 0x05BD)) + [0x05BD, 0x05C1, 0x05C2, 0x05C7] if c in cmap),
        "maqaf_05BE": int(0x05BE in cmap),
        "geresh_05F3": int(0x05F3 in cmap),
        "gershayim_05F4": int(0x05F4 in cmap),
        "digits": sum(1 for c in range(0x30, 0x3A) if c in cmap),
        "latin_upper": sum(1 for c in range(0x41, 0x5B) if c in cmap),
    }


rows = []
for branch, wt in (("main", WT_MAIN), ("2", WT_2), ("2.0.0RED", WT_RED)):
    d = os.path.join(wt, "fonts")
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if not os.path.isfile(p) or name.lower() == "desktop.ini":
            continue
        row = {"branch": branch, "file": name, "size_bytes": os.path.getsize(p), "sha256": sha256(p)}
        try:
            f = TTFont(p, lazy=True)
            row.update(names(f))
            row["glyphs"] = f["maxp"].numGlyphs
            cmap = f.getBestCmap() or {}
            row["cmap_chars"] = len(cmap)
            row.update(coverage(cmap))
        except Exception as e:  # noqa
            row["error"] = type(e).__name__
        rows.append(row)
cols = ["branch", "file", "size_bytes", "sha256", "family", "full", "ps", "glyphs", "cmap_chars",
        "hebrew_letters", "niqqud", "maqaf_05BE", "geresh_05F3", "gershayim_05F4", "digits", "latin_upper", "error"]
with open(os.path.join(OUT, "font-manifest.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in cols})

pdfs = {
    "main/book.pdf (saved, Windows/MiKTeX)": os.path.join(WT_MAIN, "book.pdf"),
    "main-recompile/book.pdf (saved book.tex, Linux)": os.path.join(OUT, "main-recompile", "book.pdf"),
    "run-main-small/book.pdf (legacy pipeline, 8 DOCX)": os.path.join(OUT, "run-main-small", "book.pdf"),
    "run-main-218/book.pdf (legacy pipeline, 218 DOCX)": os.path.join(OUT, "run-main-218", "book.pdf"),
    "2/book.pdf (saved)": os.path.join(WT_2, "book.pdf"),
    "run-2-small/book.pdf (branch 2 pipeline, 8 DOCX)": os.path.join(OUT, "run-2-small", "book.pdf"),
    "2.0.0RED/book.pdf (committed)": os.path.join(WT_RED, "book.pdf"),
    "gh-pages/book.pdf": None,
}
gh = os.path.join(WT_MAIN, "..", "wt-ghpages", "book.pdf")
pdfs["gh-pages/book.pdf"] = gh if os.path.exists(gh) else None
with open(os.path.join(OUT, "pdf-fonts.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["pdf", "font", "type", "encoding", "embedded", "subset", "unicode_map", "object_id"])
    for label, p in pdfs.items():
        if not p:
            continue
        out = subprocess.run(["pdffonts", p], capture_output=True, text=True).stdout.splitlines()[2:]
        for line in out:
            parts = line.split()
            if len(parts) >= 6:
                w.writerow([label, " ".join(parts[:-6]), *parts[-6:]])

# fonts embedded in the RED PDF, identified against the repository fonts
repo = {}
for r in rows:
    if "glyphs" in r:
        repo[(r["glyphs"], r["cmap_chars"])] = r
red = fitz.open(os.path.join(WT_RED, "book.pdf"))
seen = set()
EMB_COLS = ["pdf_font_tag", "bytes", "family", "full", "ps", "glyphs", "cmap_chars", "hebrew_letters",
            "maqaf_05BE", "gershayim_05F4", "closest_repo_font"]
with open(os.path.join(OUT, "red-pdf-embedded-fonts.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(EMB_COLS)
    for xref in range(1, red.xref_length()):
        try:
            info = red.extract_font(xref)
        except Exception:  # noqa
            continue
        if not info or not info[3] or info[0] in seen:
            continue
        seen.add(info[0])
        base, ext, ftype, content = info[0], info[1], info[2], info[3]
        tmp = os.path.join(OUT, f"red-embedded-{base.replace('+', '_')}.{ext or 'bin'}")
        with open(tmp, "wb") as g:
            g.write(content)
        row = {"pdf_font_tag": base, "bytes": len(content)}
        try:
            tf = TTFont(tmp, lazy=True)
            row.update(names(tf))
            row["glyphs"] = tf["maxp"].numGlyphs
            cmap = tf.getBestCmap() or {}
            row["cmap_chars"] = len(cmap)
            row["hebrew_letters"] = coverage(cmap)["hebrew_letters"]
            row["maqaf_05BE"] = coverage(cmap)["maqaf_05BE"]
            row["gershayim_05F4"] = coverage(cmap)["gershayim_05F4"]
            best = repo.get((row["glyphs"], row["cmap_chars"]))
            row["closest_repo_font"] = f"{best['branch']}/fonts/{best['file']}" if best else "no repo font with the same glyph and cmap count"
        except Exception as e:  # noqa
            row["error"] = type(e).__name__
        w.writerow([row.get(c, "") for c in EMB_COLS])

with open(os.path.join(OUT, "font-config-keys.json"), "w", encoding="utf-8") as f:
    cfg = {}
    for branch, wt in (("main", WT_MAIN), ("2", WT_2), ("2.0.0RED", WT_RED)):
        p = os.path.join(wt, "config.json")
        if os.path.exists(p):
            c = json.load(open(p, encoding="utf-8"))
            cfg[branch] = {k: c.get(k) for k in ("fontName", "headingFontName", "fontSize", "columns") if k in c}
    json.dump(cfg, f, ensure_ascii=False, indent=1)
print("font-manifest rows:", len(rows))
for r in rows:
    print(" ", r["branch"], "|", r["file"], "|", r.get("family"), "|", r.get("full"), "|", r.get("ps"), "| glyphs", r.get("glyphs"), "| cmap", r.get("cmap_chars"))
print(json.dumps(cfg, ensure_ascii=False))
