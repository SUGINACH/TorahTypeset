#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage 1 correction (made during Stage 4): mask the hard-coded copyright
default that four Stage 1 outputs had copied verbatim from build.js.

The generator scripts were fixed at the source (stage1_compare.py,
stage1_macro_inventory.py, stage1_report.py now mask at write time). The
regeneration inputs of Stage 1 (the legacy run log, the original work
trees) are no longer all present, so the four existing files are masked in
place with the same function the generators use. Git history keeps the
previous versions (commit 5f1144dc).

Prints per-file replacement counts only — never a value.

Usage: python3 -I stage1_mask_outputs.py <repo> <wt-main>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tt_secrets as S  # noqa: E402

repo, wt_main = sys.argv[1:3]
FILES = ('audit/CONFIG_CATALOG.csv', 'audit/LEGACY_BRANCH_COMPARISON.md',
         'audit/LEGACY_MACRO_INVENTORY.csv', 'audit/stage1_macro_summary.md',
         'audit/diffs/build.js.main-vs-2.diff', 'audit/diffs/index.html.main-vs-2.diff')
secrets = S.load_all([os.path.join(wt_main, 'config.json'), os.path.join(repo, 'config.json')],
                     [os.path.join(wt_main, 'build.js'), os.path.join(wt_main, 'index.html')])
assert secrets, 'no sensitive value found — refusing to run with an empty mask set'
for rel in FILES:
    p = os.path.join(repo, rel)
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    txt = raw.decode('utf-8-sig')
    before = S.scan_text(txt, secrets)
    hits = sum(txt.count(s) for s in secrets) + len(S.EMAIL_RE.findall(txt))
    masked = S.mask_text(txt, secrets)
    after = S.scan_text(masked, secrets)
    assert not after, (rel, after)
    with open(p, 'wb') as fh:
        fh.write((b'\xef\xbb\xbf' if bom else b'') + masked.encode('utf-8'))
    print(f'{rel} | before: {before} | replacements: {hits} | after: {after}')
