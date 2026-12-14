#!/usr/bin/env python3
"""List config-catalog keys that the Stage 4 data module does not describe
(no entry in CFG, or no line reference in LINES).
Usage: python3 -I stage4_inspect3.py
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage4_data_config as C  # noqa: E402

REPO = '/home/z/my-project/work/TorahTypeset'
with open(os.path.join(REPO, 'audit/CONFIG_CATALOG.csv'), encoding='utf-8-sig', newline='') as fh:
    catalog = list(csv.DictReader(fh))
print('catalog rows', len(catalog), '| CFG', len(C.CFG), '| LINES', len(C.LINES))
print('missing in CFG  :', [r['configKey'] for r in catalog if r['configKey'] not in C.CFG])
print('missing in LINES:', [r['configKey'] for r in catalog if r['configKey'] not in C.LINES])
print('extra in CFG    :', [k for k in C.CFG if k not in {r['configKey'] for r in catalog}])
print('extra in LINES  :', [k for k in C.LINES if k not in {r['configKey'] for r in catalog}])
