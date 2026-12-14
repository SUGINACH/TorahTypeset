#!/usr/bin/env python3
"""Report WHERE a generated Stage 4 file trips a self-check pattern, without
printing the offending value (it may be a secret).
Usage: python3 -I stage4_inspect4.py
"""
import csv
import json
import re
import sys

REPO = '/home/z/my-project/work/TorahTypeset'
WT = '/home/z/my-project/work/wt-main'

secrets = []
for cfg_path in (WT + '/config.json', REPO + '/config.json'):
    try:
        c = json.load(open(cfg_path, encoding='utf-8'))
    except Exception:
        continue
    for k in ('geminiApiKey', 'copyrightText'):
        v = c.get(k)
        if isinstance(v, str) and len(v) >= 6:
            secrets.append(v)
            secrets.extend(re.findall(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', v))
secrets = sorted(set(secrets))
email_re = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
patterns = ('undefined', 'NaN', 'TODO', 'XXX', '【')

# --- macro map: per cell -----------------------------------------------------------------
with open(REPO + '/spec/LEGACY_LATEX_MACRO_MAP.csv', encoding='utf-8-sig', newline='') as fh:
    rows = list(csv.DictReader(fh))
print('macro rows', len(rows), '| columns', len(rows[0]))
for r in rows:
    for col, val in r.items():
        hits = [s_name for s_name, s in (('secret', s) for s in secrets) if s in val]
        if email_re.search(val):
            hits.append('e-mail pattern')
        hits += [p for p in patterns if p in val]
        if hits:
            print('  row', r.get('פקודה'), '| column', col, '|', hits, '| cell length', len(val))

# --- geometry md: remaining placeholders --------------------------------------------------
gd = open(REPO + '/spec/GEOMETRY_AND_TYPOGRAPHY.md', encoding='utf-8').read()
print('geometry placeholders left:', sorted(set(re.findall(r'\{\{[a-z_0-9]+\}\}', gd))))

# --- which other generated files contain the word 'undefined' (count only) ---------------
for rel in ('spec/LEGACY_BEHAVIOR_SPEC_HE.md', 'spec/CONFIG_SEMANTICS.csv', 'reports/stage-4-report.md'):
    t = open(REPO + '/' + rel, encoding='utf-8-sig').read()
    print(rel, '| undefined:', t.count('undefined'), '| email:', len(email_re.findall(t)),
          '| secret:', sum(1 for s in secrets if s in t), '| placeholder:', len(re.findall(r'\{\{[a-z_0-9]+\}\}', t)))
sys.exit(0)
