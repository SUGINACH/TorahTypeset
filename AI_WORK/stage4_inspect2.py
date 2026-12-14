#!/usr/bin/env python3
"""Dump the measured sub-sections of the Stage 4 geometry JSON that the builder
fills into the spec (exact values, no rounding).
Usage: python3 -I stage4_inspect2.py <geometry.json>
"""
import json
import sys

d = json.load(open(sys.argv[1], encoding='utf-8'))
for key in ('text_edges_bp', 'pages_by_kind', 'header', 'body_extents', 'question_boxes',
            'ornaments', 'side_notes', 'openers', 'subheads', 'halacha_titles', 'siman_headings',
            'index', 'toc'):
    print('==', key)
    v = d[key]
    if key in ('halacha_titles', 'siman_headings', 'ornaments', 'side_notes', 'subheads',
               'question_boxes'):
        for k2, v2 in v.items():
            if isinstance(v2, dict) and '0.5' in v2:
                print(' ', k2, {k: v2[k] for k in ('0.5', '0.9', '1.0', 'n', 'min') if k in v2})
            elif isinstance(v2, list) and len(v2) > 12:
                print(' ', k2, 'list', len(v2), v2[:5], '…')
            else:
                print(' ', k2, v2 if not isinstance(v2, dict) else {k: v2[k] for k in list(v2)[:8]})
    elif key == 'index':
        print(' pages', v['pages'])
        print(' per_page', v['per_page'])
        print(' sizes', v['sizes'])
        print(' letter_heads', [(h['page'], h['letter'], h['base'], h['size']) for h in v['letter_heads']])
    else:
        print(json.dumps(v, ensure_ascii=False)[:1800])
print('== title_page.drawings')
for dr in d['title_page']['drawings']:
    print(' ', dr)
print('== size_census_chars')
for r in d['size_census_chars']:
    print(' ', r)
