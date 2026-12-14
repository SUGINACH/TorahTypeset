#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Table-shape and text sanity check for generated Markdown files.

For every Markdown table: all rows must have the same number of cells as the
header, no header cell may be empty, and no cell may be empty. Also reports
lines that contain leftover template braces, doubled words or 'None'.

Usage: python3 -I stage4_check_tables.py <file.md> [<file.md> ...]
"""
import re
import sys


def cells(line):
    # split on unescaped pipes
    parts = re.split(r'(?<!\\)\|', line.strip())
    if len(parts) >= 2 and parts[0] == '' and parts[-1] == '':
        parts = parts[1:-1]
    return [p.strip() for p in parts]


for path in sys.argv[1:]:
    lines = open(path, encoding='utf-8').read().splitlines()
    problems = []
    n_tables = 0
    in_code = False
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith('```'):
            in_code = not in_code
        if not in_code and ln.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:\-|]+\|$', lines[i + 1]):
            n_tables += 1
            head = cells(ln)
            if any(c == '' for c in head):
                problems.append((i + 1, 'empty header cell'))
            j = i + 2
            while j < len(lines) and lines[j].startswith('|'):
                row = cells(lines[j])
                if len(row) != len(head):
                    problems.append((j + 1, f'{len(row)} cells, header has {len(head)}'))
                for k, c in enumerate(row):
                    if c == '':
                        problems.append((j + 1, f'empty cell #{k + 1}'))
                j += 1
            i = j
            continue
        i += 1
    for n, ln in enumerate(lines, 1):
        if re.search(r'\{\{|\}\}', ln):
            problems.append((n, 'braces'))
        if re.search(r'\b(None|nan|NaN)\b', ln):
            problems.append((n, 'None/nan'))
        if re.search(r'\| {2,}\|', ln):
            problems.append((n, 'whitespace-only cell'))
        if re.search(r'([\u05d0-\u05ea]{3,}) \1\b', ln):
            problems.append((n, 'doubled word'))
        if ln.rstrip() != ln and ln.strip().startswith('|'):
            problems.append((n, 'trailing whitespace'))
    print(f'{path.split("/")[-1]}: lines {len(lines)}, tables {n_tables}, problems {len(problems)}')
    for p in problems[:40]:
        print('   ', p)
