#!/usr/bin/env python3
"""איתור שורות שאינן מתוחות לכל הרוחב (ragged) בפלט: שורה שמתחילה בקצה הימני של הטור
אך אינה מגיעה לקצה השמאלי — בספר עם שורה אחרונה ממורכזת אין להן הצדקה (אלא אם כן
המילה האחרונה היא סימן הערה וכדומה).

שימוש: python3 -I stage6_ragged_lines.py <lines.csv.gz> <first_body_page> [max_examples]
"""
import csv
import gzip
import sys
from collections import defaultdict


def main():
    path, first_body = sys.argv[1], int(sys.argv[2])
    max_ex = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    L = {}
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if int(r['page']) < first_body or r['zone'] not in ('right', 'left'):
                continue
            k = (int(r['page']), r['zone'], round(float(r['baseline']), 1))
            x0, x1 = float(r['x0']), float(r['x1'])
            if k in L:
                L[k][0] = min(L[k][0], x0); L[k][1] = max(L[k][1], x1); L[k][2] += ' ' + r['text']
            else:
                L[k] = [x0, x1, r['text']]
    edges = defaultdict(lambda: [1e9, -1e9])
    for (p, z, b), v in L.items():
        e = edges[(p, z)]
        e[0] = min(e[0], v[0]); e[1] = max(e[1], v[1])
    tol = 2.0
    ragged, lastlike, full = [], 0, 0
    for (p, z, b), v in sorted(L.items()):
        left, right = edges[(p, z)]
        starts = v[1] >= right - tol
        ends = v[0] <= left + tol
        if starts and ends:
            full += 1
        elif starts:
            ragged.append((p, z, b, round(right - v[0], 1), round((right - v[0]) / (right - left), 3), v[2]))
        else:
            lastlike += 1
    print(f"lines {len(L)} full {full} start-at-right-but-short {len(ragged)} centred/other {lastlike}")
    from collections import Counter
    print('fill of short-but-started lines:', sorted(Counter(int(x[4] * 10) / 10 for x in ragged).items()))
    for x in ragged[:max_ex]:
        print(x)


if __name__ == '__main__':
    main()
