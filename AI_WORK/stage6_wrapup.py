#!/usr/bin/env python3
"""איסוף ממצאים אחרונים לפני שמירת מצב: סיכום ציורים (עיטורים) ב-PDF של f3b,
בדיקת היעדר כתובות דוא\"ל בטקסט ה-PDF (נספרים התאמות בלבד — שום תוכן לא מודפס),
והעתקת תוצרים ל-download.

שימוש: /home/z/.venv/bin/python3 -I stage6_wrapup.py
"""
import csv
import glob
import os
import re
import shutil
import sys

import fitz

ROOT = '/home/z/my-project'
RUN = f'{ROOT}/work/stage6/f3b'
OUT = f'{ROOT}/download'


def drawings_summary():
    path = glob.glob(f'{RUN}/metrics/red-f3b-drawings*.csv')
    if not path:
        print('drawings csv not found')
        return
    with open(path[0], encoding='utf-8-sig') as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames
        rows = list(rd)
    print('drawings columns:', cols)
    print('total drawings:', len(rows), '| pages with drawings:', len({r.get('page') for r in rows}))
    # צבעי מילוי/קו הנפוצים (עיטורים שלנו: 240 = תיבת שאלה, 115 = קווי תווית, 64/89/0 = עיטור סיום)
    for key in [c for c in cols if c.lower() in ('fill', 'stroke', 'color', 'fill_rgb', 'stroke_rgb', 'type', 'kind')]:
        from collections import Counter
        cnt = Counter((r.get(key) or '')[:40] for r in rows)
        print(f'  by {key}:', cnt.most_common(8))
    for pg in ('20', '21'):
        sub = [r for r in rows if r.get('page') == pg]
        print(f'  page {pg}: {len(sub)} drawings')
        for r in sub[:12]:
            print('    ', {k: (v[:24] if isinstance(v, str) else v) for k, v in list(r.items())[:9]})


def pdf_checks(src):
    doc = fitz.open(src)
    text = ''.join(p.get_text() for p in doc)
    mails = len(re.findall(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', text))
    print(f'pdf pages {len(doc)} | e-mail-like matches in text: {mails} | chars {len(text)}')
    return len(doc), mails


def main():
    drawings_summary()
    src = f'{RUN}/book.pdf'
    n, mails = pdf_checks(src)
    if mails == 0:
        dst = f'{OUT}/RED_2.0.0RED_F3_candidate_f3b_{n}p.pdf'
        shutil.copy2(src, dst)
        print('copied', dst, os.path.getsize(dst))
    else:
        print('PDF NOT copied: e-mail-like text found; needs masking before delivery')
    os.makedirs(f'{OUT}/stage6_scripts', exist_ok=True)
    for name in ('stage6_fill_v2.py', 'stage6_ragged_lines.py', 'stage6_fill_compare.py',
                 'stage6_siman_open_check.py', 'stage6_legacy_open_dist.py', 'stage6_run_red.sh',
                 'stage6_patch_run.js', 'stage6_prepare_run.js', 'stage6_wrapup.py'):
        p = f'{ROOT}/scripts/{name}'
        if os.path.exists(p):
            shutil.copy2(p, f'{OUT}/stage6_scripts/{name}')
    shutil.copy2(f'{ROOT}/work/stage6/ov-f3b.json', f'{OUT}/stage6_scripts/ov-f3b.json')
    print('scripts copied:', sorted(os.listdir(f'{OUT}/stage6_scripts')))


if __name__ == '__main__':
    main()
