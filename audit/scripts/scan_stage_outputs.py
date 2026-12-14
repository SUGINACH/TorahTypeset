#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Count, per file, occurrences of the sensitive config values (and of the
hard-coded copyright default of the builders) and of e-mail patterns inside
the directories this work produced. Prints counts and file names only —
never a value.

Usage: python3 -I scan_stage_outputs.py <repo> <dir> [<dir> ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tt_secrets as S  # noqa: E402

repo = sys.argv[1]
WORK = '/home/z/my-project/work'
secrets = S.load_all(
    [f'{WORK}/wt-main/config.json', f'{repo}/config.json', f'{WORK}/wt-main/config.personal.bak.json',
     f'{repo}/config.personal.bak.json'],
    [f'{WORK}/wt-main/build.js', f'{WORK}/wt-2/build.js', f'{WORK}/wt-red/build.js', f'{repo}/build.js'])
print('distinct sensitive values loaded:', len(secrets))
TEXT_EXT = ('.md', '.csv', '.json', '.txt', '.py', '.tex', '.log', '.html', '.js', '.sh', '.yml', '.yaml', '.toml',
            '.diff')
total_files = 0
flagged = 0
for d in sys.argv[2:]:
    for root, _dirs, files in os.walk(os.path.join(repo, d)):
        for fn in sorted(files):
            if not fn.endswith(TEXT_EXT):
                continue
            p = os.path.join(root, fn)
            try:
                txt = open(p, encoding='utf-8-sig', errors='replace').read()
            except Exception as e:  # noqa: BLE001
                print('  unreadable', os.path.relpath(p, repo), type(e).__name__)
                continue
            total_files += 1
            if S.scan_text(txt, secrets):
                flagged += 1
                n_secret = sum(txt.count(s) for s in secrets)
                print(f'  {os.path.relpath(p, repo)} | secret hits: {n_secret} | e-mail hits: {len(S.EMAIL_RE.findall(txt))}')
print('files scanned:', total_files, '| flagged:', flagged)
