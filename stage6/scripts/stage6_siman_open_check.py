#!/usr/bin/env python3
"""מדידת פתיחת-סימן בפלט RED (או ישן): מרחקי בסיסים סביב תווית הסימן.

השורות ב-CSV של RED מפוצלות לפי רווחים — מקובצות מחדש לפי (עמוד, אזור, בסיס).
שימוש: python3 -I stage6_siman_open_check.py <lines.csv.gz> [first_body_page]
"""
import csv
import gzip
import re
import sys
from collections import defaultdict


def load(path):
    op = gzip.open if path.endswith('.gz') else open
    rows = []
    with op(path, 'rt', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            try:
                rows.append(r)
            except Exception:
                pass
    return rows


def group(rows):
    lines = defaultdict(list)
    for r in rows:
        key = (int(r['page']), r['zone'], round(float(r['baseline']), 1))
        lines[key].append(r)
    out = []
    for (page, zone, bl), rs in lines.items():
        rs.sort(key=lambda r: -float(r['x0']))  # RTL: מימין לשמאל
        out.append({
            'page': page, 'zone': zone, 'baseline': bl,
            'x0': min(float(r['x0']) for r in rs), 'x1': max(float(r['x1']) for r in rs),
            'size': max(float(r['size']) for r in rs),
            'font': ','.join(sorted(set(r['font'] for r in rs))),
            'text': ' '.join(r['text'] for r in rs),
        })
    out.sort(key=lambda l: (l['page'], -l['baseline']))
    return out


def pct(vals, p):
    if not vals:
        return float('nan')
    vals = sorted(vals)
    k = (len(vals) - 1) * p
    f = int(k)
    c = min(f + 1, len(vals) - 1)
    return vals[f] + (vals[c] - vals[f]) * (k - f)


def main():
    path = sys.argv[1]
    first_body = int(sys.argv[2]) if len(sys.argv) > 2 else None
    rows = load(path)
    lines = group(rows)
    by_page = defaultdict(list)
    for l in lines:
        by_page[l['page']].append(l)
    body_zones = ('right', 'left', 'full')
    from collections import Counter
    body_font = Counter(r['font'] for r in rows if r['zone'] in body_zones).most_common(1)[0][0]
    if first_body is None:
        for p in sorted(by_page):
            zs = {l['zone'] for l in by_page[p]}
            if 'right' in zs and 'left' in zs:
                first_body = p
                break
    res = []
    for p in sorted(by_page):
        if p < first_body:
            continue
        ls = sorted(by_page[p], key=lambda l: -l['baseline'])
        labels = [l for l in ls if re.match(r'^סימן\b', l['text'].strip()) and 13.0 <= l['size'] <= 15.0]
        for lab in labels:
            L = lab['baseline']
            prev = [l for l in ls if l['zone'] in body_zones and l['baseline'] < L - 8 and 11.4 <= l['size'] <= 12.6]
            prev_bl = max((l['baseline'] for l in prev), default=None)
            # שורות השאלה: בסיס אחרי התווית, גודל גוף, עד שורת תשובה ראשונה בטור
            after = [l for l in ls if l['baseline'] > L + 1 and 11.4 <= l['size'] <= 12.6]
            after.sort(key=lambda l: l['baseline'])
            q = []
            first_ans = None
            for l in after:
                # שורת השאלה כולה בגופן שאינו גוף הטקסט; שורת התשובה הראשונה מכילה את גופן הגוף
                if body_font in l['font'].split(','):
                    first_ans = l
                    break
                q.append(l)
            res.append({
                'page': p, 'label_bl': L, 'label_x0': lab['x0'], 'label_x1': lab['x1'], 'label_size': lab['size'],
                'label_font': lab['font'],
                'prev_bl': prev_bl, 'd_prev': (L - prev_bl) if prev_bl is not None else None,
                'q_lines': len(q), 'q1_bl': q[0]['baseline'] if q else None,
                'qlast_bl': q[-1]['baseline'] if q else None,
                'd_q1': (q[0]['baseline'] - L) if q else None,
                'ans_bl': first_ans['baseline'] if first_ans else None,
                'd_ans': (first_ans['baseline'] - q[-1]['baseline']) if (first_ans and q) else None,
                'q_x0': min((l['x0'] for l in q), default=None), 'q_x1': max((l['x1'] for l in q), default=None),
            })
    print('labels', len(res), 'first_body_page', first_body, 'body_font', body_font)
    for k in ('d_prev', 'd_q1', 'd_ans'):
        v = [r[k] for r in res if r[k] is not None]
        print(f"{k:6s} n={len(v):3d} min={pct(v, 0):7.2f} p10={pct(v, .1):7.2f} p25={pct(v, .25):7.2f} med={pct(v, .5):7.2f} "
              f"p75={pct(v, .75):7.2f} p90={pct(v, .9):7.2f} max={pct(v, 1):7.2f}")
    from collections import Counter
    for k in ('d_prev', 'd_q1', 'd_ans'):
        print(k, sorted(Counter(round(r[k]) for r in res if r[k] is not None).items())[:30])
    qx0 = [r['q_x0'] for r in res if r['q_x0'] is not None]
    qx1 = [r['q_x1'] for r in res if r['q_x1'] is not None]
    if qx0:
        print('q_x0 min', min(qx0), 'max', max(qx0), ' q_x1 min', min(qx1), 'max', max(qx1))
    lab = [(r['label_x0'], r['label_x1']) for r in res]
    print('label x0 min', min(a for a, b in lab), 'x1 max', max(b for a, b in lab), 'sizes', Counter(r['label_size'] for r in res).most_common(3),
          'fonts', Counter(r['label_font'] for r in res).most_common(3))
    top = [r for r in res if r['prev_bl'] is None]
    print('label at page top (no previous body line):', len(top), 'pages', [r['page'] for r in top][:60])
    print('label first-in-page baseline (top cases):', sorted(Counter(round(r['label_bl'], 1) for r in top).items())[:10])
    lim = int(sys.argv[3]) if len(sys.argv) > 3 else 25
    for r in res[:lim]:
        print(r)


if __name__ == '__main__':
    main()
