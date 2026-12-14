#!/usr/bin/env python3
"""מדידת מילוי שורות גוף בפלט (גרסה 2): אשכול שורות לפי בסיס בתוך טור (סובלנות 2.5bp,
כי מילה ראשונה בגודל שונה מקבלת בסיס שאינו זהה בדיוק), שפת הטור השמאלית לפי
השכיח (הערך הנפוץ של x0 בשורות שמתחילות בימין — לא מינימום, כי שורת כותרת חוצה
עלולה להיכנס לאותו אזור), ואז סיווג:
  full     – מתחילה בקצה הימני של הטור ומסתיימת בקצה השמאלי
  ragged   – מתחילה בימין אך מסתיימת לפני הקצה השמאלי
  other    – ממורכזת / קצרה (שורת סיום של פסקה עם centerLastLine) וכדומה
דוח: התפלגות מילוי של שורות ragged, גדלים, ודוגמאות.

שימוש: python3 -I stage6_fill_v2.py <lines.csv.gz> <first_body_page> <last_body_page> [max_examples]
"""
import csv
import gzip
import sys
from collections import Counter, defaultdict

BODY_ZONES = ('right', 'left', 'full')


def cluster(key_rows, tol=2.5):
    """מקבץ שורות (baseline, x0, x1, text, size, font) לפי קרבת בסיס."""
    rows = sorted(key_rows, key=lambda r: r[0])
    out = []
    for r in rows:
        if out and r[0] - out[-1][0][0] <= tol:
            out[-1].append(r)
        else:
            out.append([r])
    return out


def mode_left_edge(lines, right):
    """שפה שמאלית של הטור: הערך השכיח (ברזולוציה 0.5bp) של x0 בשורות שמתחילות בימין."""
    c = Counter()
    for x0, x1, _ in lines:
        if x1 >= right - 2.0:
            c[round(x0 * 2) / 2] += 1
    if not c:
        return min(x0 for x0, _, _ in lines)
    best = c.most_common(1)[0][0]
    # איחוד שכנים ±1bp (שולי עט של תו פותח שונים)
    near = [v for v in c if abs(v - best) <= 1.0]
    return min(near)


def main():
    path, first_body, last_body = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    max_ex = int(sys.argv[4]) if len(sys.argv) > 4 else 25
    per = defaultdict(list)
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            p = int(r['page'])
            if p < first_body or p > last_body or r['zone'] not in BODY_ZONES:
                continue
            per[(p, r['zone'])].append((float(r['baseline']), float(r['x0']), float(r['x1']), r['text'],
                                        float(r['size']), r['font']))
    stats = Counter()
    fill_hist = Counter()
    ragged = []
    sizes = Counter()
    last_fill = Counter()
    for (p, z), rows in sorted(per.items()):
        groups = []
        for grp in cluster(rows):
            x0 = min(r[1] for r in grp)
            x1 = max(r[2] for r in grp)
            txt = ' '.join(r[3] for r in sorted(grp, key=lambda r: -r[1]))
            size = Counter(r[4] for r in grp).most_common(1)[0][0]
            groups.append((x0, x1, txt, size, grp[0][0]))
        right = max(g[1] for g in groups)
        left = mode_left_edge([(g[0], g[1], g[2]) for g in groups], right)
        for x0, x1, txt, size, bl in groups:
            sizes[size] += 1
            starts = x1 >= right - 2.0
            ends = x0 <= left + 2.0
            fill = (right - x0) / (right - left)
            if starts and ends:
                stats['full'] += 1
            elif starts:
                stats['ragged'] += 1
                fill_hist[round(fill, 1)] += 1
                ragged.append((p, z, round(bl, 1), round(fill, 3), txt[:70]))
            else:
                stats['other'] += 1
                last_fill[round(fill, 1)] += 1
    n = sum(stats.values())
    print(f"body lines {n}: full {stats['full']} ({100 * stats['full'] / n:.1f}%), "
          f"ragged(start at right, short) {stats['ragged']} ({100 * stats['ragged'] / n:.1f}%), "
          f"other {stats['other']} ({100 * stats['other'] / n:.1f}%)")
    print("fill histogram of ragged lines:", sorted(fill_hist.items()))
    print("fill histogram of other lines:  ", sorted(last_fill.items()))
    print("line sizes:", sizes.most_common(8))
    for x in ragged[:max_ex]:
        print(x)


if __name__ == '__main__':
    main()
