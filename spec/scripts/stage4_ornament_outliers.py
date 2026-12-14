#!/usr/bin/env python3
"""Stage 4 check: which ornament has a negative "gap after last text line" and what
is on the pages that carry it. Usage:
  /home/z/.venv/bin/python3 stage4_ornament_outliers.py <book.pdf> <elements.csv>
"""
import csv
import sys
from collections import defaultdict

import fitz

pdf, elements_csv = sys.argv[1], sys.argv[2]
doc = fitz.open(pdf)
kinds = defaultdict(list)
for r in csv.DictReader(open(elements_csv, encoding='utf-8-sig')):
    kinds[r['kind']].append((int(r['page']), round(float(r['baseline_y']), 1), r['text'][:50]))

siman = defaultdict(list)
for p, b, tx in kinds['siman_heading']:
    siman[p].append(b)

for pno in sorted({p for p, b, tx in kinds['ornament']}):
    page = doc[pno - 1]
    dia = [d['rect'] for d in page.get_drawings() if d['rect'].width < 8 and d['rect'].height < 8 and d['rect'].width > 2.5]
    if not dia:
        continue
    top = min(r.y0 for r in dia)
    bot = max(r.y1 for r in dia)
    spans = [s for b in page.get_text('dict')['blocks'] if b.get('lines') for l in b['lines'] for s in l['spans']
             if s['text'].strip() and s['origin'][1] > 70]
    prev = [s for s in spans if s['origin'][1] < top - 3 and s['size'] > 11]
    if not prev:
        print(f'page {pno}: NO text line above the ornament (top={top:.2f}); siman bases={siman.get(pno)}; '
              f'first spans={[(round(s["origin"][1], 2), round(s["size"], 2), s["text"][:25]) for s in spans[:4]]}')
        continue
    gap = top - max(s['origin'][1] for s in prev)
    if gap < 20 or gap > 60:
        s = max(prev, key=lambda s: s['origin'][1])
        print(f'page {pno}: gap={gap:.2f} top={top:.2f} bot={bot:.2f}; last large span base={s["origin"][1]:.2f} '
              f'size={s["size"]:.2f} text={s["text"][:40]!r}; siman bases={siman.get(pno)}; n_dia={len(dia)}')
