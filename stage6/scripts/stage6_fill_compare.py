#!/usr/bin/env python3
"""השוואת מילוי עמודים בין פלט RED לספר הישן: שורות גוף, בסיס ראשון/אחרון, שורות לעמוד.

שימוש: python3 -I stage6_fill_compare.py <lines.csv.gz> <label> [<lines.csv.gz> <label> ...]
"""
import csv
import gzip
import sys
from collections import defaultdict


def load(path):
    op = gzip.open if path.endswith('.gz') else open
    pages = defaultdict(lambda: defaultdict(set))   # page -> zone -> set(baselines)
    sizes = defaultdict(int)
    with op(path, 'rt', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            p = int(r['page'])
            z = r['zone']
            if z in ('right', 'left', 'full', 'header', 'footer', 'margin-right', 'margin-left'):
                pages[p][z].add(round(float(r['baseline']), 1))
            if z in ('right', 'left'):
                sizes[round(float(r['size']), 1)] += 1
    return pages, sizes


def pct(vals, p):
    vals = sorted(vals)
    if not vals:
        return float('nan')
    k = (len(vals) - 1) * p
    f = int(k)
    c = min(f + 1, len(vals) - 1)
    return vals[f] + (vals[c] - vals[f]) * (k - f)


def analyse(path, label):
    pages, sizes = load(path)
    body = []
    for p, z in sorted(pages.items()):
        n = len(z.get('right', ())) + len(z.get('left', ()))
        if n >= 6 and z.get('right') and z.get('left'):
            bls = sorted(z['right'] | z['left'])
            body.append((p, n, bls[0], bls[-1], len(z['right']), len(z['left'])))
    if not body:
        print(label, 'no body pages')
        return
    first = [b[2] for b in body]
    last = [b[3] for b in body]
    lines = [b[1] for b in body]
    print(f"== {label}: body pages {len(body)} (pages {body[0][0]}..{body[-1][0]}), total body lines {sum(lines)}")
    print(f"   first baseline med {pct(first, .5):.2f} (min {min(first):.2f}) | last baseline med {pct(last, .5):.2f} (max {max(last):.2f})")
    print(f"   lines/page med {pct(lines, .5):.1f} p10 {pct(lines, .1):.1f} p25 {pct(lines, .25):.1f} p75 {pct(lines, .75):.1f} max {max(lines)}")
    print(f"   sizes (rows): " + ', '.join(f"{s}:{n}" for s, n in sorted(sizes.items(), key=lambda kv: -kv[1])[:6]))
    # עמודים בהם הטורים אינם מאוזנים (בסיס אחרון שונה ביותר מ-17bp)
    unbal = [(b[0], b[3] - b[2]) for b in body]
    return body


if __name__ == '__main__':
    args = sys.argv[1:]
    for i in range(0, len(args), 2):
        analyse(args[i], args[i + 1])
