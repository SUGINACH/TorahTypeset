#!/usr/bin/env python3
"""Print a compact structure of the Stage 4 measurement JSON and the data-module
entry shapes, so the builder can be written against the real keys.
Usage: python3 -I stage4_inspect.py <geometry.json>
"""
import json
import sys


def show(obj, depth=0, maxdepth=2, prefix=''):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, dict) and depth < maxdepth:
                print(f'{prefix}{k}: dict({len(v)}) keys={list(v.keys())[:12]}')
                if depth + 1 < maxdepth:
                    show(v, depth + 1, maxdepth, prefix + '  ')
            elif isinstance(v, list):
                print(f'{prefix}{k}: list({len(v)}) {v[:6]}')
            else:
                print(f'{prefix}{k}: {v!r}')
    else:
        print(prefix, type(obj), obj)


d = json.load(open(sys.argv[1], encoding='utf-8'))
show(d)
