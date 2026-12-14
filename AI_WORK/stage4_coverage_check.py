#!/usr/bin/env python3
"""Stage 4 helper: list inventory macro names that have no entry in the data modules,
and the inventory names with their kind, so that nothing is left undocumented.

Usage: python3 -I stage4_coverage_check.py <repo-root>
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage4_data_macros_b  # noqa: E402  (imports part A and registers everything)
from stage4_data_macros_a import MACROS  # noqa: E402

root = sys.argv[1]
inv = os.path.join(root, 'audit', 'LEGACY_MACRO_INVENTORY.csv')
rows = list(csv.DictReader(open(inv, encoding='utf-8-sig')))
names = [r['name'] for r in rows]
print('inventory rows:', len(rows), 'distinct names:', len(set(names)))
missing = [r for r in rows if r['name'] not in MACROS]
print('inventory names without data entry:', len(missing))
for r in missing:
    print('  MISSING', r['kind'], r['name'], '| body uses:', r['used_in_main_book_tex_body'],
          '| defined in build.js:', r['defined_in_main_build_js'])
extra = [k for k in MACROS if k not in set(names)]
print('data entries not in inventory:', extra)
kinds = {}
for r in rows:
    kinds[r['kind']] = kinds.get(r['kind'], 0) + 1
print('kinds:', kinds)
