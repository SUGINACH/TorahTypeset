#!/usr/bin/env python3
"""אחוזונים של מרחקי פתיחת-סימן בספר הישן (work/stage6/legacy/siman-layout.csv).

שימוש: python3 -I stage6_legacy_open_dist.py [csv]
"""
import csv
import sys

path = sys.argv[1] if len(sys.argv) > 1 else '/home/z/my-project/work/stage6/legacy/siman-layout.csv'
cols = ['d_orn_from_last', 'd_head_from_orn', 'd_head_from_last', 'd_boxtop_from_head',
        'd_q1_from_boxtop', 'd_boxbot_from_q_last', 'd_after_from_boxbot', 'd_after_from_qlast',
        'col_delta_before', 'box_x0', 'box_x1', 'box_h']
rows = list(csv.DictReader(open(path, encoding='utf-8')))
print('rows', len(rows))


def pct(vals, p):
    if not vals:
        return None
    vals = sorted(vals)
    k = (len(vals) - 1) * p
    f = int(k)
    c = min(f + 1, len(vals) - 1)
    return vals[f] + (vals[c] - vals[f]) * (k - f)


for c in cols:
    vals = [float(r[c]) for r in rows if r[c] not in ('', None)]
    if not vals:
        print(c, 'no data')
        continue
    print(f"{c:22s} n={len(vals):3d} min={min(vals):7.2f} p10={pct(vals, .1):7.2f} p25={pct(vals, .25):7.2f} "
          f"med={pct(vals, .5):7.2f} p75={pct(vals, .75):7.2f} p90={pct(vals, .9):7.2f} max={max(vals):7.2f}")

# התפלגות בזיבוב של מרחק תיבה->תשובה ומרחק שאלה אחרונה->תשובה
from collections import Counter
for c in ('d_after_from_boxbot', 'd_after_from_qlast', 'd_head_from_last', 'd_orn_from_last'):
    cnt = Counter(round(float(r[c]), 0) for r in rows if r[c] not in ('', None))
    print(c, sorted(cnt.items())[:40])

# האם המרחק תלוי במספר שורות השאלה?
by_q = {}
for r in rows:
    if r['d_after_from_boxbot'] in ('', None):
        continue
    by_q.setdefault(r['question_lines'], []).append(float(r['d_after_from_boxbot']))
for k in sorted(by_q, key=lambda x: int(x)):
    v = sorted(by_q[k])
    print('question_lines', k, 'n', len(v), 'min', v[0], 'med', pct(v, .5), 'max', v[-1])

# עמודים שבהם הכותרת בראש העמוד (אין שורה קודמת)
top = [r for r in rows if r['last_line_before'] == '']
print('heading-first-on-page', len(top), 'boxtop-head', sorted(set(round(float(r['d_boxtop_from_head']), 2) for r in top)))
