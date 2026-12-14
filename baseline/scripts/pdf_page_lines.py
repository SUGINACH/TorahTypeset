#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Print the text lines of one PDF page with font, size and position.
Exploration helper for Stages 2–3 (read-only).

Usage: pdf_page_lines.py <pdf> <page-number-1-based> [max-lines]
"""
import sys

import fitz

pdf, pno = sys.argv[1], int(sys.argv[2])
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 60
doc = fitz.open(pdf)
page = doc[pno - 1]
print("page", pno, "| size", page.rect.width, "x", page.rect.height, "| rotation", page.rotation)
n = 0
for blk in page.get_text("dict")["blocks"]:
    for ln in blk.get("lines", []):
        parts = []
        for sp in ln["spans"]:
            parts.append(f"[{sp['font']} {round(sp['size'], 1)} b{sp['flags']}] {sp['text']}")
        print(f"y={ln['bbox'][1]:7.1f} x={ln['bbox'][0]:6.1f}-{ln['bbox'][2]:6.1f} | " + " ".join(parts)[:150])
        n += 1
        if n >= limit:
            sys.exit(0)
