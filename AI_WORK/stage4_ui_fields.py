#!/usr/bin/env python3
"""Stage 4 helper: metadata of every cfg* field in the legacy UI (index.html).

For each element with id="cfg..." this records the user-facing label, the tag,
the input type, the min/max/step attributes and (for <select>) the options.

Usage: stage4_ui_fields.py <index.html> <out.json>
"""
import html
import json
import re
import sys


def strip_tags(s):
    s = re.sub(r'<span class="val-badge"[^>]*>.*?</span>', '', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def main():
    src_path, out_path = sys.argv[1], sys.argv[2]
    raw = open(src_path, encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'<(input|select|textarea)\b([^>]*?)\bid="(cfg[A-Za-z0-9]+)"([^>]*)>', raw):
        tag, pre, cid, post = m.group(1), m.group(2), m.group(3), m.group(4)
        attrs = dict(re.findall(r'([a-zA-Z-]+)="([^"]*)"', pre + ' ' + post))
        start = m.start()
        # enclosing chunk: a checkbox label, or the nearest preceding <div class="field" ...> / <label>
        lab_open = raw.rfind('<label', 0, start)
        div_open = raw.rfind('<div class="field', 0, start)
        if lab_open > div_open and 'checkbox-row' in raw[lab_open:lab_open + 60]:
            label = strip_tags(raw[m.end():raw.find('</label>', start)])
        elif div_open != -1:
            chunk = raw[div_open:raw.find('</div>', start)]
            lm = re.search(r'<label[^>]*>(.*?)</label>', chunk, flags=re.S)
            label = strip_tags(lm.group(1)) if lm else ''
        elif lab_open != -1:
            label = strip_tags(raw[lab_open:raw.find('</label>', start)])
        else:
            label = ''
        if tag == 'select':
            end = raw.find('</select>', start)
            options = [(v, strip_tags(t)) for v, t in
                       re.findall(r'<option value="([^"]*)"[^>]*>(.*?)</option>', raw[start:end], flags=re.S)]
        else:
            options = []
        # visual card choices bound to a hidden input: <div data-choice-target="cfgX"> ... data-val="v"
        vc = re.search(r'<div class="visual-choices" data-choice-target="' + re.escape(cid) + r'">(.*?)'
                       r'<input type="hidden" id="' + re.escape(cid) + '"', raw, flags=re.S)
        if vc:
            options = [(v, strip_tags(t)) for v, t in
                       re.findall(r'<div class="v-choice" data-val="([^"]*)">.*?<div class="v-choice-label">(.*?)</div>',
                                  vc.group(1), flags=re.S)]
        rec = {'label': label, 'tag': tag}
        for k in ('type', 'min', 'max', 'step', 'placeholder'):
            if k in attrs:
                rec[k] = attrs[k]
        if options:
            rec['options'] = options
        out[cid] = rec
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('fields:', len(out))
    for cid, rec in out.items():
        print(cid, '|', rec['label'], '|', rec.get('type', rec['tag']),
              '|', ' '.join(f'{k}={rec[k]}' for k in ('min', 'max', 'step') if k in rec),
              '|', '; '.join(f'{v}={t}' for v, t in rec.get('options', [])))


if __name__ == '__main__':
    main()
