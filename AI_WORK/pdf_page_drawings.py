#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Print the vector drawings of one PDF page (rules, filled boxes, ornament
shapes) with their geometry, so that layout decorations can be identified by
measurement.

Usage: pdf_page_drawings.py <pdf> <page> [max-rows]
"""
import sys

import fitz

pdf, pno = sys.argv[1], int(sys.argv[2])
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 400
doc = fitz.open(pdf)
page = doc[pno - 1]
print(f"page {pno} size {page.rect.width:.2f} x {page.rect.height:.2f} "
      f"(rotation {page.rotation}); images {len(page.get_images())}; links {len(page.get_links())}")
rows = []
for d in page.get_drawings():
    r = d["rect"]
    kinds = "".join(sorted({it[0] for it in d["items"]}))
    fill = d.get("fill")
    color = d.get("color")
    rows.append((r.y0, r.x0, kinds, r.width, r.height, fill, color, d.get("width"), len(d["items"])))
rows.sort()
print(f"drawings: {len(rows)}")
for y0, x0, kinds, w, h, fill, color, lw, n in rows[:limit]:
    f = "-" if fill is None else "(%d,%d,%d)" % tuple(round(c * 255) for c in fill)
    c = "-" if color is None else "(%d,%d,%d)" % tuple(round(v * 255) for v in color)
    print(f"y {y0:7.2f} x {x0:7.2f}  w {w:7.2f} h {h:6.2f}  items {kinds:4s} n={n:3d} fill {f:14s} stroke {c:14s} lw {lw}")
