#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 4 — component geometry of the legacy book, measured span by span.

Everything here is measured on the PDF text layer and on the vector drawings of
the legacy book (main/book.pdf); nothing is inferred from how a page looks.
The block / column edges per page parity are the ones measured in Stage 3
(baseline/legacy-text-extraction/main/legacy-main-summary.json).

Usage:
  stage4_component_geometry.py <book.pdf> <stage3-extraction-dir> <out.json>

Sections (keys of the output JSON):
  pdf_sha256, pages_by_kind, header, title_page, blank_page, toc, part_title,
  halacha_titles, siman_headings, question_boxes, ornaments, side_notes,
  openers, subheads, body_extents, index, sizes
"""
import csv
import gzip
import hashlib
import json
import os
import statistics
import sys
from collections import Counter, defaultdict

import fitz

PDF, EXTRACT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def q(vals, ps=(0.5, 0.9, 1.0)):
    """Quantiles of a list of numbers (nearest-rank)."""
    if not vals:
        return {}
    s = sorted(vals)
    out = {}
    for p in ps:
        k = min(len(s) - 1, max(0, int(round(p * (len(s) - 1)))))
        out[str(p)] = round(s[k], 2)
    out['n'] = len(s)
    out['min'] = round(s[0], 2)
    return out


def stats(vals):
    if not vals:
        return {'n': 0}
    return {'n': len(vals), 'median': round(statistics.median(vals), 2), 'min': round(min(vals), 2),
            'max': round(max(vals), 2)}


summary = json.load(open(os.path.join(EXTRACT, 'legacy-main-summary.json'), encoding='utf-8'))
edges = summary['text_edges']
page_metrics = {int(r['page']): r for r in
                csv.DictReader(open(os.path.join(EXTRACT, 'legacy-main-page-metrics.csv'), encoding='utf-8-sig'))}
elements = list(csv.DictReader(open(os.path.join(EXTRACT, 'legacy-main-elements.csv'), encoding='utf-8-sig')))
drawings = list(csv.DictReader(open(os.path.join(EXTRACT, 'legacy-main-drawings.csv'), encoding='utf-8-sig')))
doc = fitz.open(PDF)

out = {'pdf': os.path.basename(PDF), 'pdf_sha256': sha256(PDF), 'pages': len(doc),
       'page_size_bp': {'w': round(doc[0].rect.width, 2), 'h': round(doc[0].rect.height, 2)},
       'text_edges_bp': edges, 'errors': {}}


def parity_of(page_no):
    return 'odd' if page_no % 2 == 1 else 'even'


def E(page_no):
    return edges[parity_of(page_no)]


# ---------------------------------------------------------------- pages by kind
kinds = defaultdict(list)
for p, r in page_metrics.items():
    kinds[r['kind']].append(p)
out['pages_by_kind'] = {k: {'pages': sorted(v), 'count': len(v)} for k, v in kinds.items()}

# ------------------------------------------------------------------ span cache
# spans[page] = list of dict(x0,x1,y0,y1,base,size,font,flags,text)
spans = {}
for pno in range(1, len(doc) + 1):
    page = doc[pno - 1]
    lst = []
    for b in page.get_text('dict')['blocks']:
        if b.get('type') != 0:
            continue
        for ln in b['lines']:
            for sp in ln['spans']:
                if not sp['text'].strip():
                    continue
                lst.append({'x0': sp['bbox'][0], 'x1': sp['bbox'][2], 'y0': sp['bbox'][1], 'y1': sp['bbox'][3],
                            'base': sp['origin'][1], 'size': sp['size'], 'font': sp['font'],
                            'flags': sp['flags'], 'text': sp['text']})
    spans[pno] = lst


def is_bold(sp):
    return ('Bold' in sp['font']) or (sp['flags'] & 16)


def near(a, b, tol=1.5):
    return abs(a - b) <= tol


def baseline_set(kind):
    return {(int(e['page']), round(float(e['baseline_y']), 1)) for e in elements if e['kind'] == kind}


siman_bases = baseline_set('siman_heading')
subhead_bases = baseline_set('subhead')
halacha_bases = baseline_set('halacha_title')
ornament_bases = baseline_set('ornament')


def on_base(pno, base, bases):
    return any(pp == pno and near(bb, base) for pp, bb in bases)


# ---------------------------------------------------------------------- header
try:
    hdr = {}
    for par in ('odd', 'even'):
        L, R = edges[par]['L'], edges[par]['R']
        rec = {'baseline': [], 'book_edge_from_block': [], 'pagenum_edge_from_block': [], 'halacha_x0': [],
               'halacha_x1': [], 'book_size': Counter(), 'halacha_size': Counter(), 'pagenum_size': Counter(),
               'samples': []}
        for pno in kinds['body'] + kinds['index'] + kinds['toc']:
            if parity_of(pno) != par:
                continue
            hs = [s for s in spans[pno] if s['base'] < 70 and s['y0'] > 20]
            if not hs:
                continue
            rec['baseline'].append(round(max(s['base'] for s in hs), 2))
            bold = [s for s in hs if is_bold(s) and s['size'] > 11]
            for s in bold:
                # nearest block edge on the side the segment sits
                if s['x1'] > (L + R) / 2:
                    rec['book_edge_from_block' if par == 'odd' else 'pagenum_edge_from_block'].append(
                        round(R - s['x1'], 2))
                else:
                    rec['pagenum_edge_from_block' if par == 'odd' else 'book_edge_from_block'].append(
                        round(s['x0'] - L, 2))
            regular = [s for s in hs if not is_bold(s) and 9.5 < s['size'] < 11.5]
            for s in regular:
                rec['halacha_x0'].append(round(s['x0'], 2))
                rec['halacha_x1'].append(round(s['x1'], 2))
                rec['halacha_size'][round(s['size'], 2)] += 1
            for s in bold:
                (rec['book_size'] if s['size'] > 11 else rec['pagenum_size'])[round(s['size'], 2)] += 1
            if len(rec['samples']) < 3 and regular:
                rec['samples'].append({'page': pno, 'segments': [
                    {'text': s['text'][:40], 'x0': round(s['x0'], 2), 'x1': round(s['x1'], 2),
                     'base': round(s['base'], 2), 'size': round(s['size'], 2), 'font': s['font']} for s in hs]})
        hdr[par] = {'baseline': stats(rec['baseline']),
                    'inner_side_segment_gap_from_block_edge_bp': stats(rec['book_edge_from_block']),
                    'outer_side_segment_gap_from_block_edge_bp': stats(rec['pagenum_edge_from_block']),
                    'halacha_name_x0': q(rec['halacha_x0']), 'halacha_name_x1': q(rec['halacha_x1']),
                    'sizes': {'book': dict(rec['book_size']), 'halacha': dict(rec['halacha_size']),
                              'page_number': dict(rec['pagenum_size'])},
                    'samples': rec['samples']}
    rules = defaultdict(list)
    for d in drawings:
        if d['kind'] == 'header_rule':
            rules[parity_of(int(d['page']))].append((float(d['y0']), float(d['x0']), float(d['x1']),
                                                   float(d['line_width'] or 0)))
    hdr['rule'] = {}
    for par, v in rules.items():
        hdr['rule'][par] = {'y': stats([a for a, _, _, _ in v]), 'x0': stats([b for _, b, _, _ in v]),
                            'x1': stats([c for _, _, c, _ in v]), 'width_pt': stats([d for _, _, _, d in v])}
    out['header'] = hdr
except Exception as ex:  # noqa: BLE001
    out['errors']['header'] = repr(ex)

# ------------------------------------------------------------------ title page
try:
    tp = [kinds['title'][0]] if kinds.get('title') else [1]
    t = tp[0]
    W, H = doc[t - 1].rect.width, doc[t - 1].rect.height
    lines = []
    for s in sorted(spans[t], key=lambda s: (round(s['base'], 1), -s['x1'])):
        lines.append({'text': s['text'][:60], 'base': round(s['base'], 2), 'size': round(s['size'], 2),
                      'bold': is_bold(s), 'font': s['font'], 'x0': round(s['x0'], 2), 'x1': round(s['x1'], 2),
                      'xc': round((s['x0'] + s['x1']) / 2, 2), 'from_top': round(s['base'], 2),
                      'from_bottom': round(H - s['base'], 2)})
    dr = [{'kind': d['kind'], 'x0': float(d['x0']), 'y0': float(d['y0']), 'x1': float(d['x1']), 'y1': float(d['y1']),
           'w': float(d['w']), 'h': float(d['h']), 'stroke': d['stroke_rgb'], 'fill': d['fill_rgb'],
           'line_width': float(d['line_width'] or 0)} for d in drawings if int(d['page']) == t]
    for d in dr:
        d['from_right_edge'] = round(W - d['x1'], 2)
        d['from_left_edge'] = round(d['x0'], 2)
        d['from_top_edge'] = round(d['y0'], 2)
        d['from_bottom_edge'] = round(H - d['y1'], 2)
    out['title_page'] = {'page': t, 'text_lines': lines, 'drawings': dr, 'page_w': round(W, 2), 'page_h': round(H, 2)}
except Exception as ex:  # noqa: BLE001
    out['errors']['title_page'] = repr(ex)

# ----------------------------------------------------------------- blank page
try:
    b = kinds['blank']
    out['blank_page'] = {'pages': b,
                         'text_spans': sum(len(spans[p]) for p in b),
                         'drawings': sum(1 for d in drawings if int(d['page']) in b)}
except Exception as ex:  # noqa: BLE001
    out['errors']['blank_page'] = repr(ex)

# ------------------------------------------------------------------------ TOC
try:
    toc = {'pages': kinds['toc'], 'per_page': []}
    for pno in kinds['toc']:
        ss = [s for s in spans[pno] if s['base'] >= 70]
        sizes = Counter(round(s['size'], 2) for s in ss)
        toc['per_page'].append({'page': pno, 'lines': len({round(s['base'], 1) for s in ss}),
                                'x0': round(min(s['x0'] for s in ss), 2) if ss else None,
                                'x1': round(max(s['x1'] for s in ss), 2) if ss else None,
                                'top_baseline': round(min(s['base'] for s in ss), 2) if ss else None,
                                'bottom_baseline': round(max(s['base'] for s in ss), 2) if ss else None,
                                'sizes': dict(sizes)})
    first = kinds['toc'][0]
    toc['first_page_title'] = [{'text': s['text'], 'base': round(s['base'], 2), 'size': round(s['size'], 2),
                                'x0': round(s['x0'], 2), 'x1': round(s['x1'], 2)} for s in spans[first]
                               if s['base'] >= 70 and s['size'] > 15]
    out['toc'] = toc
except Exception as ex:  # noqa: BLE001
    out['errors']['toc'] = repr(ex)

# ----------------------------------------------------------------- part title
try:
    pt = []
    for e in elements:
        if e['kind'] != 'part_title':
            continue
        pno = int(e['page'])
        base = float(e['baseline_y'])
        ss = [s for s in spans[pno] if near(s['base'], base)]
        nxt = [s['base'] for s in spans[pno] if s['base'] > base + 2 and s['size'] < 19]
        pt.append({'page': pno, 'text': e['text'], 'base': round(base, 2), 'size': round(ss[0]['size'], 2) if ss else None,
                   'bold': is_bold(ss[0]) if ss else None, 'x0': round(min(s['x0'] for s in ss), 2) if ss else None,
                   'x1': round(max(s['x1'] for s in ss), 2) if ss else None,
                   'block_center': round((E(pno)['L'] + E(pno)['R']) / 2, 2),
                   'next_smaller_baseline': round(min(nxt), 2) if nxt else None})
    out['part_title'] = pt
except Exception as ex:  # noqa: BLE001
    out['errors']['part_title'] = repr(ex)

# -------------------------------------------------------------- halacha titles
try:
    ht = {'size': Counter(), 'gap_above': [], 'gap_below': [], 'top_offset': [], 'center_offset': [], 'pages': []}
    for e in elements:
        if e['kind'] != 'halacha_title':
            continue
        pno, base = int(e['page']), float(e['baseline_y'])
        ss = [s for s in spans[pno] if near(s['base'], base)]
        if not ss:
            continue
        ht['size'][round(ss[0]['size'], 2)] += 1
        prev = [s['base'] for s in spans[pno] if s['base'] < base - 3 and s['base'] > 70]
        nxt = [s['base'] for s in spans[pno] if s['base'] > base + 3]
        if prev:
            ht['gap_above'].append(round(base - max(prev), 2))
        else:
            ht['top_offset'].append(round(base - 83.66, 2))
        if nxt:
            ht['gap_below'].append(round(min(nxt) - base, 2))
        xc = (min(s['x0'] for s in ss) + max(s['x1'] for s in ss)) / 2
        ht['center_offset'].append(round(xc - (E(pno)['L'] + E(pno)['R']) / 2, 2))
        ht['pages'].append(pno)
    ht = {k: (v if isinstance(v, dict) or isinstance(v, list) and k == 'pages' else q(v)) for k, v in ht.items()}
    out['halacha_titles'] = ht
except Exception as ex:  # noqa: BLE001
    out['errors']['halacha_titles'] = repr(ex)

# --------------------------------------------------------------- siman headings
try:
    sh = {'size': Counter(), 'flanking_glyph_size': Counter(), 'top_offset_when_first_on_page': [],
          'gap_above': [], 'gap_to_question_top': [],
          'rule_x0_from_block_L': [], 'rule_x1_from_block_R': [], 'center_offset': []}
    qrules = defaultdict(list)
    for d in drawings:
        if d['kind'] == 'siman_rule':
            qrules[int(d['page'])].append((float(d['y0']), float(d['x0']), float(d['x1']), float(d['line_width'] or 0)))
    for e in elements:
        if e['kind'] != 'siman_heading':
            continue
        pno, base = int(e['page']), float(e['baseline_y'])
        ss = [s for s in spans[pno] if near(s['base'], base)]
        if not ss:
            continue
        sh['flanking_glyph_size'][round(ss[0]['size'], 2)] += 1
        stxt = [s for s in ss if s['size'] > 9]  # the heading text, not the flanking diamonds
        sh['size'][round(max(s['size'] for s in stxt), 2) if stxt else round(ss[0]['size'], 2)] += 1
        prev = [s['base'] for s in spans[pno] if s['base'] < base - 3 and s['base'] > 70]
        if prev:
            sh['gap_above'].append(round(base - max(prev), 2))
        else:
            sh['top_offset_when_first_on_page'].append(round(base - 83.66, 2))
        xc = (min(s['x0'] for s in ss) + max(s['x1'] for s in ss)) / 2
        sh['center_offset'].append(round(xc - (E(pno)['L'] + E(pno)['R']) / 2, 2))
        rl = [r for r in qrules.get(pno, []) if abs(r[0] - ss[0]['y1']) < 12]
        if rl:
            sh['rule_x0_from_block_L'].append(round(min(r[1] for r in rl) - E(pno)['L'], 2))
            sh['rule_x1_from_block_R'].append(round(E(pno)['R'] - max(r[2] for r in rl), 2))
    sh = {k: (v if isinstance(v, dict) else q(v)) for k, v in sh.items()}
    out['siman_headings'] = sh
except Exception as ex:  # noqa: BLE001
    out['errors']['siman_headings'] = repr(ex)

# --------------------------------------------------------------- question boxes
try:
    qb = {'x0_from_block_L': defaultdict(list), 'x1_from_block_R': defaultdict(list), 'width': [],
          'pad_left_bp': [], 'pad_right_bp': [], 'pad_top_bp': [], 'pad_bottom_bp': [], 'lines_per_box': Counter(),
          'text_size': Counter(), 'box_top_minus_siman_baseline': [], 'first_answer_base_minus_box_bottom': []}
    for d in drawings:
        if d['kind'] != 'question_box':
            continue
        pno = int(d['page'])
        x0, y0, x1, y1 = float(d['x0']), float(d['y0']), float(d['x1']), float(d['y1'])
        par = parity_of(pno)
        qb['x0_from_block_L'][par].append(round(x0 - edges[par]['L'], 2))
        qb['x1_from_block_R'][par].append(round(edges[par]['R'] - x1, 2))
        qb['width'].append(round(x1 - x0, 2))
        inside = [s for s in spans[pno] if x0 - 1 <= s['x0'] and s['x1'] <= x1 + 1 and y0 - 1 <= s['y0'] and s['y1'] <= y1 + 1]
        bases = sorted({round(s['base'], 1) for s in inside})
        qb['lines_per_box'][len(bases)] += 1
        for s in inside:
            qb['text_size'][round(s['size'], 2)] += 1
        if inside:
            qb['pad_left_bp'].append(round(min(s['x0'] for s in inside) - x0, 2))
            qb['pad_right_bp'].append(round(x1 - max(s['x1'] for s in inside), 2))
            qb['pad_top_bp'].append(round(min(s['y0'] for s in inside) - y0, 2))
            qb['pad_bottom_bp'].append(round(y1 - max(s['y1'] for s in inside), 2))
            sb = [b for pp, b in siman_bases if pp == pno and b < min(bases)]
            if sb:
                qb['box_top_minus_siman_baseline'].append(round(y0 - max(sb), 2))
            after = [s['base'] for s in spans[pno] if s['base'] > max(bases) + 3 and not (x0 - 1 <= s['x0'] and s['x1'] <= x1 + 1)]
            if after:
                qb['first_answer_base_minus_box_bottom'].append(round(min(after) - y1, 2))
    qb = {k: (dict(v) if isinstance(v, Counter) else {p: q(x) for p, x in v.items()} if isinstance(v, defaultdict) else q(v))
          for k, v in qb.items()}
    out['question_boxes'] = qb
except Exception as ex:  # noqa: BLE001
    out['errors']['question_boxes'] = repr(ex)

# ------------------------------------------------------------------- ornaments
try:
    orn = {'diamond_ys_per_page': defaultdict(list), 'rule_y': defaultdict(list), 'x_extents': [],
           'center_offset': [], 'gap_after_last_text_line': [], 'gap_to_next_siman_baseline': [],
           'ornaments_on_body_pages': 0, 'at_page_top_pages': []}
    for d in drawings:
        pno = int(d['page'])
        if d['kind'] == 'ornament_diamond':
            orn['diamond_ys_per_page'][pno].append((float(d['y0']), float(d['y1']), float(d['x0']), float(d['x1'])))
        elif d['kind'] == 'ornament_rule':
            orn['rule_y'][pno].append((float(d['y0']), float(d['x0']), float(d['x1']), float(d['line_width'] or 0)))
    for pno, ds in orn['diamond_ys_per_page'].items():
        if pno not in kinds['body']:
            continue  # the title page carries an ornament too; body ornaments only here
        # one ornament = a cluster of diamonds less than 20bp apart (a page may carry two)
        groups = []
        for d in sorted(ds):
            if groups and d[0] - groups[-1][-1][1] < 20:
                groups[-1].append(d)
            else:
                groups.append([d])
        rl_all = orn['rule_y'].get(pno, [])
        for g in groups:
            top, bot = min(d[0] for d in g), max(d[1] for d in g)
            orn['ornaments_on_body_pages'] += 1
            rl = [r for r in rl_all if abs(r[0] - top) < 12]
            x0 = min([d[2] for d in g] + [r[1] for r in rl])
            x1 = max([d[3] for d in g] + [r[2] for r in rl])
            orn['x_extents'].append((round(x0, 2), round(x1, 2)))
            orn['center_offset'].append(round((x0 + x1) / 2 - (E(pno)['L'] + E(pno)['R']) / 2, 2))
            prev = [s['base'] for s in spans[pno] if s['base'] < top - 3 and s['base'] > 70 and s['size'] > 11]
            if prev:
                orn['gap_after_last_text_line'].append(round(top - max(prev), 2))
            else:
                # the closing ornament of the previous siman flowed to the top of this page
                orn['at_page_top_pages'].append(pno)
            nxt = [b for pp, b in siman_bases if pp == pno and b > bot]
            if nxt:
                orn['gap_to_next_siman_baseline'].append(round(min(nxt) - bot, 2))
    orn['diamond_y_example'] = orn['diamond_ys_per_page'][sorted(orn['diamond_ys_per_page'])[0]]
    orn['rule_width_pt'] = q([r[3] for v in orn['rule_y'].values() for r in v])
    orn_final = {
        'pages_with_ornament': len([p for p in orn['diamond_ys_per_page'] if p in kinds['body']]),
        'ornaments_on_body_pages': orn['ornaments_on_body_pages'],
        'at_page_top_pages': sorted(orn['at_page_top_pages']),
        'rule_width_pt': orn['rule_width_pt'],
        'center_offset_from_block_center_bp': q(orn['center_offset']),
        'top_of_diamond_minus_last_text_baseline_bp': q(orn['gap_after_last_text_line']),
        'bottom_of_diamond_to_next_siman_baseline_bp': q(orn['gap_to_next_siman_baseline']),
        'x_extents_x0_bp': q([a for a, _ in orn['x_extents']]),
        'x_extents_x1_bp': q([b for _, b in orn['x_extents']]),
        'diamond_example_first_page': orn['diamond_ys_per_page'][sorted(orn['diamond_ys_per_page'])[0]],
    }
    out['ornaments'] = orn_final
except Exception as ex:  # noqa: BLE001
    out['errors']['ornaments'] = repr(ex)

# ------------------------------------------------------------------ side notes
try:
    sn = {'size': Counter(), 'bold_share': [0, 0], 'blocks': 0, 'side': Counter(), 'per_parity': defaultdict(lambda: defaultdict(list)),
          'x0': [], 'x1': [], 'width': [], 'line_pitch': [], 'top_vs_paragraph_first_baseline': []}
    for pno in kinds['body']:
        par = parity_of(pno)
        L, R = edges[par]['L'], edges[par]['R']
        notes = [s for s in spans[pno] if 7.0 < s['size'] < 8.0]
        if not notes:
            continue
        # group into blocks: same horizontal band, baselines within 12bp
        notes.sort(key=lambda s: s['base'])
        # left-side notes share their left edge (raggedright), right-side notes their right edge
        for s in notes:
            s['_side'] = 'left' if s['x1'] <= L + 1 else 'right' if s['x0'] >= R - 1 else 'inside'
            s['_edge'] = s['x0'] if s['_side'] == 'left' else s['x1']
        blocks = []
        for s in notes:
            for blk in blocks:
                if blk[-1]['_side'] == s['_side'] and abs(blk[-1]['_edge'] - s['_edge']) < 3 \
                        and 0 < s['base'] - blk[-1]['base'] < 12:
                    blk.append(s)
                    break
            else:
                blocks.append([s])
        for blk in blocks:
            sn['blocks'] += 1
            x0, x1 = min(s['x0'] for s in blk), max(s['x1'] for s in blk)
            side = 'left_of_block' if x1 <= L + 1 else 'right_of_block' if x0 >= R - 1 else 'inside_block'
            sn['side'][f'{par}:{side}'] += 1
            for s in blk:
                sn['size'][round(s['size'], 2)] += 1
                sn['bold_share'][1 if is_bold(s) else 0] += 1
            if side == 'left_of_block':
                sn['per_parity'][par]['gap_from_block_edge'].append(round(L - x1, 2))
                sn['per_parity'][par]['outer_edge_from_page_edge'].append(round(x0, 2))
            elif side == 'right_of_block':
                sn['per_parity'][par]['gap_from_block_edge'].append(round(x0 - R, 2))
                sn['per_parity'][par]['outer_edge_from_page_edge'].append(round(doc[pno - 1].rect.width - x1, 2))
            sn['x0'].append(round(x0, 2)); sn['x1'].append(round(x1, 2)); sn['width'].append(round(x1 - x0, 2))
            bs = sorted({round(s['base'], 1) for s in blk})
            sn['line_pitch'] += [round(b - a, 2) for a, b in zip(bs, bs[1:])]
            # paragraph first baseline: nearest larger body baseline in the adjacent column
            first = bs[0]
            col_lo, col_hi = (L, edges[par]['lcol_x1']) if side == 'left_of_block' else (edges[par]['rcol_x0'], R) \
                if side == 'right_of_block' else (L, R)
            cands = [s['base'] for s in spans[pno] if s['size'] > 11 and col_lo - 2 <= s['x0'] <= col_hi + 2
                     and first - 10 <= s['base'] <= first + 10]
            if cands:
                # positive = the note's first baseline is lower than the paragraph's first baseline
                sn['top_vs_paragraph_first_baseline'].append(round(first - min(cands, key=lambda b: abs(b - first)), 2))
    sn_final = {
        'blocks': sn['blocks'],
        'size_bp': dict(sn['size']),
        'bold_spans': sn['bold_share'][1], 'regular_spans': sn['bold_share'][0],
        'block_side_counts': dict(sn['side']),
        'per_parity': {p: {kk: q(vv) for kk, vv in d.items()} for p, d in sn['per_parity'].items()},
        'block_width_bp': q(sn['width']),
        'line_pitch_bp': q(sn['line_pitch']),
        'note_first_baseline_minus_paragraph_first_baseline_bp': q(sn['top_vs_paragraph_first_baseline']),
    }
    out['side_notes'] = sn_final
except Exception as ex:  # noqa: BLE001
    out['errors']['side_notes'] = repr(ex)

# --------------------------------------------------------------------- openers
try:
    op = defaultdict(lambda: defaultdict(list))
    for pno in kinds['body']:
        par = parity_of(pno)
        L, R = edges[par]['L'], edges[par]['R']
        G = edges[par]['G']
        for s in spans[pno]:
            if not (13.5 < s['size'] < 14.3) or not is_bold(s):
                continue
            if on_base(pno, s['base'], siman_bases):
                continue
            xc = (s['x0'] + s['x1']) / 2
            col = 'right' if xc > G else 'left'
            col_r = R if col == 'right' else edges[par]['lcol_x1']
            key = f'{par}:{col}'
            op[key]['overhang_bp'].append(round(s['x1'] - col_r, 2))
            op[key]['width_bp'].append(round(s['x1'] - s['x0'], 2))
            op[key]['size'].append(round(s['size'], 2))
            # the gap after the opener is not measured here: span boxes include the trailing
            # space, so the word-box measurement of Stage 3 (5.75bp median) is the valid one.
    out['openers'] = {k: {kk: q(vv) for kk, vv in v.items()} for k, v in op.items()}
except Exception as ex:  # noqa: BLE001
    out['errors']['openers'] = repr(ex)

# -------------------------------------------------------------------- subheads
try:
    sub = {'size': Counter(), 'center_offset': [], 'gap_above': [], 'gap_below': []}
    for pno, base in sorted(subhead_bases):
        ss = [s for s in spans[pno] if near(s['base'], base) and 12 < s['size'] < 14]
        if not ss:
            continue
        sub['size'][round(ss[0]['size'], 2)] += 1
        xc = (min(s['x0'] for s in ss) + max(s['x1'] for s in ss)) / 2
        G = edges[parity_of(pno)]['G']
        col_c = (edges[parity_of(pno)]['rcol_x0'] + edges[parity_of(pno)]['R']) / 2 if xc > G else \
            (edges[parity_of(pno)]['L'] + edges[parity_of(pno)]['lcol_x1']) / 2
        sub['center_offset'].append(round(xc - col_c, 2))
        prev = [s['base'] for s in spans[pno] if s['base'] < base - 3 and s['base'] > 70]
        nxt = [s['base'] for s in spans[pno] if s['base'] > base + 3]
        if prev:
            sub['gap_above'].append(round(base - max(prev), 2))
        if nxt:
            sub['gap_below'].append(round(min(nxt) - base, 2))
    sub = {k: (dict(v) if isinstance(v, Counter) else q(v)) for k, v in sub.items()}
    out['subheads'] = sub
except Exception as ex:  # noqa: BLE001
    out['errors']['subheads'] = repr(ex)

# --------------------------------------------------------------- body extents
try:
    be = defaultdict(lambda: defaultdict(list))
    for pno in kinds['body']:
        par = parity_of(pno)
        for s in spans[pno]:
            if 11.8 < s['size'] < 12.1 and s['base'] > 70 and s['base'] < 700:
                be[par]['x0'].append(round(s['x0'], 2))
                be[par]['x1'].append(round(s['x1'], 2))
    out['body_extents'] = {p: {'x0': q(v['x0']), 'x1': q(v['x1'])} for p, v in be.items()}
except Exception as ex:  # noqa: BLE001
    out['errors']['body_extents'] = repr(ex)

# ---------------------------------------------------------------------- index
try:
    ix = {'pages': kinds['index'], 'per_page': [], 'letter_heads': [], 'sizes': Counter()}
    for pno in kinds['index']:
        ss = [s for s in spans[pno] if s['base'] >= 70]
        for s in ss:
            ix['sizes'][round(s['size'], 2)] += 1
        ix['per_page'].append({'page': pno, 'x0': round(min(s['x0'] for s in ss), 2) if ss else None,
                               'x1': round(max(s['x1'] for s in ss), 2) if ss else None,
                               'top_baseline': round(min(s['base'] for s in ss), 2) if ss else None,
                               'bottom_baseline': round(max(s['base'] for s in ss), 2) if ss else None})
    for e in elements:
        if e['kind'] != 'index_letter':
            continue
        pno, base = int(e['page']), float(e['baseline_y'])
        ss = [s for s in spans[pno] if near(s['base'], base)]
        if ss:
            ix['letter_heads'].append({'page': pno, 'letter': e['text'], 'base': round(base, 2),
                                       'size': round(ss[0]['size'], 2), 'x0': round(min(s['x0'] for s in ss), 2),
                                       'x1': round(max(s['x1'] for s in ss), 2)})
    ix['sizes'] = dict(ix['sizes'])
    out['index'] = ix
except Exception as ex:  # noqa: BLE001
    out['errors']['index'] = repr(ex)

# ----------------------------------------------------------------- size census
try:
    sc = Counter()
    for pno in range(1, len(doc) + 1):
        for s in spans[pno]:
            sc[(round(s['size'], 2), s['font'])] += len(s['text'])
    out['size_census_chars'] = [{'size': k[0], 'font': k[1], 'chars': v} for k, v in sc.most_common(40)]
except Exception as ex:  # noqa: BLE001
    out['errors']['size_census'] = repr(ex)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print('written', OUT)
for k in ('pdf_sha256', 'pages_by_kind', 'errors'):
    print(k, json.dumps(out[k], ensure_ascii=False))
