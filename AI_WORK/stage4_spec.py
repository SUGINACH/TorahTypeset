#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage 4 builder: writes the legacy-engine behaviour specification.

Outputs (inside the repository clone, branch 2.0.0RED):
  spec/LEGACY_BEHAVIOR_SPEC_HE.md
  spec/LEGACY_LATEX_MACRO_MAP.csv
  spec/CONFIG_SEMANTICS.csv
  spec/GEOMETRY_AND_TYPOGRAPHY.md
  spec/data/legacy-component-geometry.json, spec/data/ui-fields.json
  spec/scripts/*.py, spec/scripts/stage4_geometry_probe.tex
  reports/stage-4-report.md

Usage: python3 -I stage4_spec.py
Every conversion is computed here; nothing is converted by hand.
"""
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path('/home/z/my-project')
REPO = ROOT / 'work/TorahTypeset'
WT = ROOT / 'work/wt-main'
W4 = ROOT / 'work/stage4'
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import stage4_tables as T  # noqa: E402
import stage4_data_macros_a as MA  # noqa: E402

SNAP = {k: dict(v) for k, v in MA.MACROS.items()}
import stage4_data_macros_b as MB  # noqa: E402  (registers kernel commands; stubs two names)

for _k in ('currentHalacha', 'torahheadingfont'):
    assert _k in SNAP, _k
    MA.MACROS[_k] = SNAP[_k]      # the full description of part A wins over the stub
MACROS = MA.MACROS

from stage4_data_config import CFG, LINES  # noqa: E402
from stage4_data_content_a import sec_intro, sec_flow_example  # noqa: E402
from stage4_data_content_b import sec_geometry, sec_typography  # noqa: E402
from stage4_data_content_c import sec_headings, sec_notes, sec_quality, sec_limits  # noqa: E402
import tt_secrets as S  # noqa: E402

# values that no output of this builder may contain: the API key, the
# copyright footer of the config files and the hard-coded default of build.js
SECRETS = S.load_all([WT / 'config.json', REPO / 'config.json'], [WT / 'build.js', REPO / 'build.js'])


def mask(txt):
    return S.mask_text(txt, SECRETS)


def tidy_tables(text):
    """Markdown tables of the generated documents: no empty header cell and no
    empty cell (an em dash marks "no value"). Escaped pipes (`\\|`) are left alone."""
    lines = text.split('\n')
    sep = re.compile(r'^\|[\s:\-|]*-[\s:\-|]*\|$')   # a separator row has at least one dash
    empty = re.compile(r'(?<!\\)\|\s+\|')
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not (s.startswith('|') and s.endswith('|')) or sep.match(s):
            continue
        is_header = i + 1 < len(lines) and sep.match(lines[i + 1].strip())
        if is_header and re.match(r'^\|\s+\|', s):
            parts = s[1:-1].split('|')
            parts[0] = ' פריט '
            if len(parts) == 2 and parts[1].strip() == '':
                parts[1] = ' ערך '
            s = '|' + '|'.join(parts) + '|'
        for _ in range(12):
            new = empty.sub('| — |', s)
            if new == s:
                break
            s = new
        lines[i] = s
    return '\n'.join(lines)


def masked_rows(rows):
    return [{k: mask(str(v)) for k, v in r.items()} for r in rows]


def stray_undefined(txt):
    """Count 'undefined' outside its legitimate uses (the LaTeX test
    `\\@ifundefined`, the JS comparisons `=== undefined` / `!== undefined`)."""
    t = re.sub(r'@?ifundefined', '', txt)
    t = re.sub(r'[!=]==?\s*undefined', '', t)
    return len(re.findall(r'\bundefined\b', t))

PT_BP, CM_BP, CM_PT, CM_PX, PX_BP, PT_PX = T.PT_BP, T.CM_BP, T.CM_PT, T.CM_PX, T.PX_BP, T.PT_PX
f2 = T.f2
problems = []


def rd(path):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def git(*args):
    return subprocess.run(['git', '-C', str(REPO), *args], check=True, capture_output=True, text=True).stdout.strip()


def med(d):
    """median of a quantile dict ({'0.5': …}) or of a summary dict ({'median': …})."""
    return d['0.5'] if '0.5' in d else d['median']


def q(d, which='0.5'):
    return d[which]


# --------------------------------------------------------------------------- inputs
geo = json.load(open(W4 / 'legacy-component-geometry.json', encoding='utf-8'))
assert not geo['errors'], geo['errors']
ui = json.load(open(W4 / 'ui_fields.json', encoding='utf-8'))
catalog = rd(REPO / 'audit/CONFIG_CATALOG.csv')
inventory = rd(REPO / 'audit/LEGACY_MACRO_INVENTORY.csv')
manifest = rd(REPO / 'baseline/font-manifest.csv')
elements = rd(REPO / 'baseline/legacy-text-extraction/main/legacy-main-elements.csv')
spec3 = (REPO / 'baseline/legacy-layout-spec.md').read_text(encoding='utf-8')
tex_lines = open(WT / 'book.tex', encoding='utf-8').read().splitlines()
tex = '\n'.join(tex_lines)
probe_log = (W4 / 'probe/stage4_geometry_probe.log').read_text(encoding='utf-8', errors='replace')

assert len(catalog) == 73, len(catalog)
assert len(inventory) == 186, len(inventory)
missing_cfg = [r['configKey'] for r in catalog if r['configKey'] not in CFG]
assert not missing_cfg, missing_cfg

# ---------------------------------------------------- coverage of the macro inventory
ALIAS = {
    ('control-symbol', '\\\\ (double backslash)'): '\\',
    ('babelfont-family', 'rm'): 'babelfont-family rm',
    ('newif', 'showpageborder'): 'newif showpageborder',
}
inv_use = {r['name']: r['used_in_main_book_tex_body'] for r in inventory}
mrows, missing_mac = T.macro_rows(inventory, MACROS, ALIAS)
assert not missing_mac, missing_mac
assert len(mrows) == 186, len(mrows)

# ------------------------------------------------------------- Stage 3 quality values
def s3(label):
    m = re.search(r'\| ' + re.escape(label) + r' \| ([^|]+) \| ([^|]+) \|', spec3)
    assert m, label
    return m.group(1).strip(), m.group(2).strip()


gap_med, red_gap_med = (s3('מרווח בין מילים — חציון')[i] for i in (0, 1))
gap_p90 = s3('מרווח בין מילים — אחוזון 90')[0]
gap_p99 = s3('מרווח בין מילים — אחוזון 99')[0]
gap_max = s3('מרווח בין מילים — מקסימום')[0]
opener_gap, red_opener_gap = (s3('מרווח אחרי מילת פתיחה מודגשת — חציון')[i] for i in (0, 1))
chars_per_line, red_chars_per_line = (s3('תווים בשורה ארוכה')[i] for i in (0, 1))
col_end = s3('הפרש תחתית הטורים בעמודי סוף סימן — חציון / אחוזון 90 של הערך המוחלט')[0]
col_cont = s3('הפרש תחתית הטורים בעמודי המשך — חציון / אחוזון 90 של הערך המוחלט')[0]
side_note_lines, red_side_note_lines = (s3('שורות הערות שול (סך הכל)')[i] for i in (0, 1))
gg, red_gg = (s3('תווים דמויי גרשיים / גרש בשכבת הטקסט')[i] for i in (0, 1))
out_pages, red_out_pages = (s3('עמודים עם שורות מחוץ לבלוק הטקסט')[i] for i in (0, 1))
col_balance_end, col_balance_end_p90 = [x.strip() for x in col_end.split('/')]
col_balance_cont, col_balance_cont_p90 = [x.strip() for x in col_cont.split('/')]
gershayim_chars, geresh_chars = [x.strip() for x in gg.split('/')]


def s3_row(label):
    m = re.search(r'\| ' + re.escape(label) + r' \|[^|\n]*\|[^|\n]*\| ([\d.]+) \|', spec3)
    assert m, label
    return m.group(1)


lowest = s3_row('תחתית הגליפים הנמוכה ביותר')
bottom_space = s3_row('מרווח מינימלי מתחתית הדף')
m = re.search(r'בסיס השורה הראשונה ב-([\d.]+)bp', spec3)
assert m
first_base = m.group(1)
m = re.search(r'מרווח בין בסיסים ([\d.]+)bp \(([\d.]+)pt\)', spec3)
assert m
pitch_bp, pitch_pt = m.group(1), m.group(2)

# ------------------------------------------------------------- geometry probe (LuaLaTeX)
def pv(key):
    m = re.search(key + r'=(-?[\d.]+)pt', probe_log)
    assert m, key
    return float(m.group(1))


P = {k: pv(k) for k in ('textwidth', 'textheight', 'topmargin', 'headheight', 'headsep', 'marginparwidth', 'marginparsep')}
m = re.search(r'pagedir=(\w+) bodydir=(\w+)', probe_log)
assert m
pagedir, bodydir = m.group(1), m.group(2)
m = re.search(r'oddleft=(-?[\d.]+)pt evenleft=(-?[\d.]+)pt', probe_log)
oddleft, evenleft = (float(m.group(1)), float(m.group(2))) if m else (None, None)

# ---------------------------------------------------- effective values of the built book
def rx(p, flags=0):
    m = re.search(p, tex, flags)
    assert m, f'book.tex: pattern not found: {p}'
    return m


def built_values():
    b = {}
    w = float(rx(r'paperwidth=([\d.]+)cm').group(1))
    h = float(rx(r'paperheight=([\d.]+)cm').group(1))
    name = next((n for n, pw, ph, *_ in T.PRESETS if abs(pw - w) < 0.01 and abs(ph - h) < 0.01), None)
    b['pageSize'] = f'`{name}` ({w:g}×{h:g} ס"מ)' if name else f'custom ({w:g}×{h:g} ס"מ)'
    for key, side in (('marginInnerCm', 'inner'), ('marginOuterCm', 'outer'), ('marginTopCm', 'top'), ('marginBottomCm', 'bottom')):
        b[key] = rx(r'(?<![a-zA-Z])' + side + r'=([\d.]+)cm').group(1) + ' ס"מ'
    bf = rx(r'\\babelfont\{rm\}\[Path=\./fonts/, Script=Hebrew, Renderer=HarfBuzz, BoldFont=([^\]]+)\]\{([^}]+)\}')
    b['fontName'] = f'`{bf.group(2)}` (כתיב מודגש: `{bf.group(1)}`)'
    hf = rx(r'\\newcommand\{\\torahheadingfont\}\{([^}]*)\}').group(1).strip()
    b['headingFontName'] = 'אין גופן נפרד לכותרות (ריק)' if hf == '' else f'`{hf}`'
    st = rx(r'\\newcommand\{\\settorahfont\}\{\\fontsize\{([\d.]+)pt\}\{([\d.]+)pt\}')
    base, skip = float(st.group(1)), float(st.group(2))
    b['fontSize'] = f'{st.group(1)}pt'
    b['lineSpacingFactor'] = f'{skip / base:.2f} (מרווח שורות {st.group(2)}pt)'
    tp = rx(r'\\newcommand\{\\tparen\}\[1\]\{\{\\fontsize\{([\d.]+)pt\}\{([\d.]+)pt\}')
    b['parenScale'] = f'{float(tp.group(1)) / base:.2f} (סוגריים בגודל {tp.group(1)}pt)'
    par = rx(r'\\newcommand\{\\torahpar\}\[3\].*?\\addvspace\{([\d.]+)em', re.S).group(1)
    b['paragraphGapEm'] = f'{par}em'
    rx(r'\\newcommand\{\\torahpar\}.*?\\hangafter=-(\d+)', re.S)
    b['windowStyle'] = 'פעיל (חלון: `\\hangafter` בפסקאות הפתיחה)'
    b['windowLines'] = rx(r'\\newcommand\{\\torahpar\}.*?\\hangafter=-(\d+)', re.S).group(1)
    op = rx(r'\\newcommand\{\\torahpar\}.*?\\fontsize\{([\d.]+)pt\}\{[\d.]+pt\}\\selectfont #1\}', re.S)
    b['openerScale'] = f'{float(op.group(1)) / base:.2f} (מילת פתיחה בגודל {op.group(1)}pt)'
    b['openerBold'] = 'true' if rx(r'\\newcommand\{\\torahpar\}.*?\\sbox\{\\chalonbox\}\{\\textbf\{\\fontsize', re.S) else 'false'
    b['centerLastLine'] = 'true' if rx(r'\\leftskip=0pt plus 0\.5fil') else 'false'
    rx(r'\\begin\{multicols\}\{(\d)\}')
    b['columns'] = rx(r'\\begin\{multicols\}\{(\d)\}').group(1)
    b['columnSepCm'] = rx(r'\\setlength\{\\columnsep\}\{([\d.]+)cm\}').group(1) + ' ס"מ'
    b['columnRuleWidthPt'] = '0 (אין קו מפריד)' if '\\setlength{\\columnseprule}' not in tex else 'יש קו'
    b['preventWidows'] = 'true' if '\\clubpenalty=10000' in tex and '\\widowpenalty=10000' in tex else 'false'
    b['titlePageStyle'] = 'ornate_frame' if '\\fcolorbox{black!85}{white}' in tex else (
        'double_frame' if '\\setlength{\\fboxrule}{1.3pt}' in tex else ('classic' if '\\fcolorbox' not in tex else 'אחר'))
    b['titleFontSizePt'] = rx(r'\\fontsize\{([\d.]+)pt\}\{[\d.]+pt\}\\selectfont\\textbf\{\\torahheadingfont ' + re.escape('מעט צרי') + r'\}').group(1)
    b['blankPageAfterTitle'] = 'true' if '\\null\\thispagestyle{empty}\\clearpage' in tex else 'false'
    b['headerStyle'] = 'classic_rule' if '\\headrulefill' in tex else 'אחר'
    b['pageNumberPosition'] = 'header' if re.search(r'\\fancyhead\[[A-Z]+\]\{[^\n]*\\thepage', tex) else 'footer'
    b['simanHeaderStyle'] = 'decorated' if rx(r'\\newcommand\{\\simanheader\}.*?\\rule\{1\.5cm\}\{0\.5pt\}', re.S) else 'אחר'
    b['questionBoxStyle'] = 'shaded' if rx(r'\\newcommand\{\\simanheader\}.*?\\colorbox\{black!6\}', re.S) else 'אחר'
    body = tex[tex.index('\\begin{document}'):]
    b['sectionNotesMode'] = 'margin' if '\\torahsidemark{' in body else 'none'
    b['keepQuestionWithAnswer'] = 'true' if rx(r'\\newcommand\{\\simanheader\}.*?\+6\\baselineskip', re.S) else 'false'
    b['ornamentStyle'] = 'diamonds' if rx(r'\\newcommand\{\\torahornament\}.*?\\rotatebox\{45\}', re.S) else 'אחר'
    b['partFontSizePt'] = rx(r'\\newcommand\{\\torahpart\}\[1\].*?\\fontsize\{([\d.]+)pt\}', re.S).group(1)
    b['halachaFontSizePt'] = rx(r'\\newcommand\{\\torahhalacha\}\[1\].*?\\fontsize\{([\d.]+)pt\}', re.S).group(1)
    b['subheadStyle'] = 'centered_bold' if rx(r'\\newcommand\{\\torahsubhead\}.*?\\centering\\textbf', re.S) else 'אחר'
    b['sectionNotesMode'] = 'margin' if '\\torahsidemark{' in body else 'none'
    b['sectionNoteFontSizePt'] = rx(r'\\newcommand\{\\torahsidemark\}.*?\\fontsize\{([\d.]+)pt\}', re.S).group(1)
    b['inlineTagStyle'] = 'bar' if rx(r'\\newcommand\{\\torahinlinetag\}.*?\\vrule width 2\.2pt', re.S) else 'אחר'
    b['footnoteFontSizePt'] = rx(r'\\renewcommand\{\\@makefntext\}\[1\].*?\\fontsize\{([\d.]+)pt\}', re.S).group(1)
    b['footnoteRuleWidthPct'] = rx(r'\\footnoterule\}\{\\kern-3pt \\hrule width ([\d.]+)\\textwidth').group(1).lstrip('0').lstrip('.') + ' מרוחב הבלוק (0.35)'
    b['footnoteRuleAlign'] = 'right' if '\\hrule width' in tex and '\\centerline{\\rule' not in tex else 'center'
    b['footnoteMarkStyle'] = 'superscript' if '\\renewcommand{\\@makefnmark}' not in tex else 'אחר'
    b['footnoteNumbering'] = 'running' if '\\setcounter{footnote}{0}' not in tex else 'per-siman'
    b['includeToc'] = 'true' if '\\tocsiman{' in tex else 'false'
    b['includeIndex'] = 'true' if 'מפתח העניינים' in tex else 'false'
    n_mc = tex.count('\\begin{multicols}')
    b['tocColumns'] = '1' if n_mc == tex.count('\\simanheader{sim:') + 1 else '2'
    idx = tex[tex.index('\\gdef\\currentHalacha{מפתח העניינים'):]
    b['indexColumns'] = re.search(r'\\begin\{multicols\}\{(\d)\}', idx).group(1)
    b['pageNote'] = rx(r'\\newcommand\{\\bookPageNoteText\}\{([^}]*)\}').group(1) or "(ריק)"
    # the copyright text is sensitive: only its emptiness is reported
    b['copyrightText'] = '(ריק בספר שנבנה)' if rx(r'\\newcommand\{\\bookCopyrightText\}\{([^}]*)\}').group(1).strip() == '' else '(טקסט לא ריק — מוסתר)'
    return b


BUILT = built_values()
# keys whose printed value was also measured in the PDF (Stage 3/4 measurements)
MEASURED_KEYS = frozenset((
    'pageSize', 'marginInnerCm', 'marginOuterCm', 'marginTopCm', 'marginBottomCm', 'fontName',
    'fontSize', 'lineSpacingFactor', 'parenScale', 'openerScale', 'openerBold', 'columns', 'columnSepCm',
    'partFontSizePt', 'halachaFontSizePt', 'sectionNotesMode', 'sectionNoteFontSizePt', 'titleFontSizePt',
    'titlePageStyle', 'includeToc', 'includeIndex', 'tocColumns', 'indexColumns', 'subheadStyle', 'windowStyle',
    'simanHeaderStyle', 'questionBoxStyle', 'ornamentStyle', 'headerStyle', 'pageNumberPosition',
))

# --------------------------------------------------------------------------- values
g = geo
te = g['text_edges_bp']
odd, even = te['odd'], te['even']
page_w, page_h = g['page_size_bp']['w'], g['page_size_bp']['h']
cfg_vals = {r['configKey']: r['main_config_value'] for r in catalog}
W_CM, H_CM = 18.2, 25.7
INNER_CM, OUTER_CM, TOP_CM, BOTTOM_CM = 2.6, 2.4, 2.6, 2.4
tw_cm, th_cm = W_CM - INNER_CM - OUTER_CM, H_CM - TOP_CM - BOTTOM_CM
tw_bp, th_bp = tw_cm * CM_BP, th_cm * CM_BP
colsep_bp = 0.65 * CM_BP
colw_bp = (tw_bp - colsep_bp) / 2
meas_tw = odd['R'] - odd['L']
for label, a, b in (('text width', tw_bp, meas_tw), ('column width', colw_bp, odd['colw']), ('gutter', colsep_bp, odd['gutter'])):
    assert abs(a - b) < 0.15, (label, a, b)

body_top_pt = 72.0 + P['topmargin'] + P['headheight'] + P['headsep']
block_bottom_pt = body_top_pt + P['textheight']
block_bottom_bp = block_bottom_pt * PT_BP
folio_base_bp = block_bottom_bp + 30 * PT_BP

body_pages = g['pages_by_kind']['body']['pages']
heading_per_page = Counter(int(r['page']) for r in elements if r['kind'] == 'siman_heading')
one = sum(1 for p in body_pages if heading_per_page.get(p, 0) == 1)
two = sum(1 for p in body_pages if heading_per_page.get(p, 0) == 2)
none = sum(1 for p in body_pages if heading_per_page.get(p, 0) == 0)
first_on_page = g['siman_headings']['top_offset_when_first_on_page']['n']
n_siman = g['siman_headings']['size']
n_siman_total = sum(int(v) for v in n_siman.values())
mid_page = n_siman_total - first_on_page
assert (one, two, none, n_siman_total) == (134, 2, 100, 138), (one, two, none, n_siman_total)
assert mid_page == 94, mid_page
n_siman_note = (f'ב-{one} מתוך {len(body_pages)} עמודי הגוף יש כותרת סימן אחת, ב-{two} עמודים שתי כותרות '
                f'({one + two} עמודים נושאי כותרת, {n_siman_total} סימנים), ו-{none} עמודים הם עמודי המשך ללא כותרת; '
                f'{first_on_page} כותרות הן השורה הראשונה בעמודן, ו-{mid_page} מופיעות בהמשכו של עמוד שבו הסתיים הסימן הקודם. ')

sn = g['side_notes']
bsc = sn['block_side_counts']
orn = g['ornaments']
qb = g['question_boxes']
hdr = g['header']
census = g['size_census_chars']
size_tbl, seen_sizes = T.size_table(census)
unexplained = [c for c in census if round(c['size'], 2) not in seen_sizes]
assert not unexplained, unexplained

draw = g['title_page']['drawings']
tf = [d for d in draw if d['kind'] == 'title_frame']
fr = [d for d in draw if d['kind'] == 'filled_rect']
title_x0 = min(d['x0'] for d in fr)
title_x1 = max(d['x1'] for d in fr)
title_y0 = min(d['y0'] for d in tf)
title_y1 = max(d['y1'] for d in tf)
# formula check of the title frame size (build.js:1633-1650)
frame_w_pt = 0.84 * P['textwidth'] + 2 * 16 + 2 * 0.5 + 2 * 5 + 2 * 1.8
frame_h_pt = 0.82 * P['textheight'] + 2 * 16 + 2 * 0.5 + 2 * 5 + 2 * 1.8
assert abs(frame_w_pt * PT_BP - (title_x1 - title_x0)) < 0.6, (frame_w_pt * PT_BP, title_x1 - title_x0)
assert abs(frame_h_pt * PT_BP - (title_y1 - title_y0)) < 0.6, (frame_h_pt * PT_BP, title_y1 - title_y0)
qbox_w_pt = 0.82 * P['textwidth'] + 2 * 8
assert abs(qbox_w_pt * PT_BP - med(qb['width'])) < 0.2

title_xc = sorted(round(l['xc'], 2) for l in g['title_page']['text_lines'])
opener_count = sum(g['openers'][k]['size']['n'] for k in g['openers'])
bold_chars = sum(c['chars'] for c in census if abs(c['size'] - 11.96) < 0.005 and 'Bold' in c['font'])
em_bp = next(c['size'] for c in census if abs(c['size'] - 12 * PT_BP) < 0.02)
toc_lines_total = sum(p['lines'] for p in g['toc']['per_page'])

V = {
    # units
    'pt_in_bp': f'{PT_BP:.5f}', 'cm_in_bp': f'{CM_BP:.4f}', 'cm_in_pt': f'{CM_PT:.4f}',
    'px_in_bp': f'{PX_BP:.2f}', 'body_size': f2(12 * PT_BP),
    'pt_vs_bp_pct': f'{(72.27 / 72 - 1) * 100:.2f}',
    'presets_table': '\n'.join(T.presets_table()),
    # margins / block
    'odd_block': f"{odd['L']:.2f}–{odd['R']:.2f}", 'even_block': f"{even['L']:.2f}–{even['R']:.2f}",
    'inner': f2(INNER_CM * CM_BP), 'outer': f2(OUTER_CM * CM_BP),
    'odd_gutter_center': f2(odd['G']), 'even_gutter_center': f2(even['G']),
    'tw': f2(tw_bp), 'th': f2(th_bp), 'gap': f2(colsep_bp), 'colw': f2(colw_bp),
    'col_balance_end': col_balance_end, 'col_balance_end_p90': col_balance_end_p90,
    'n_siman_per_page_note': n_siman_note,
    'hdr_base': f2(med(hdr['odd']['baseline'])), 'hdr_rule_y': f2(med(hdr['rule']['odd']['y'])),
    'hdr_rule_odd_x0': f2(med(hdr['rule']['odd']['x0'])), 'hdr_rule_odd_x1': f2(med(hdr['rule']['odd']['x1'])),
    'hdr_rule_even_x0': f2(med(hdr['rule']['even']['x0'])), 'hdr_rule_even_x1': f2(med(hdr['rule']['even']['x1'])),
    'first_base': first_base, 'folio_base': f2(folio_base_bp),
    'lowest': lowest, 'bottom_space': bottom_space,
    # side notes
    'note_w': f2(1.6 * CM_BP), 'note_gap': f2(med(sn['per_parity']['odd']['gap_from_block_edge'])),
    'note_right': str(bsc['odd:right_of_block'] + bsc['even:right_of_block']),
    'note_left': str(bsc['odd:left_of_block'] + bsc['even:left_of_block']),
    'note_min_edge': f2(min(sn['per_parity']['odd']['outer_edge_from_page_edge']['min'],
                            sn['per_parity']['even']['outer_edge_from_page_edge']['min'])),
    'note_base_offset': f2(med(sn['note_first_baseline_minus_paragraph_first_baseline_bp'])),
    'note_size': f2(float(next(iter(sn['size_bp'])))), 'note_pitch': f2(med(sn['line_pitch_bp'])),
    'note_blocks': str(sn['blocks']), 'note_spans': str(sn['bold_spans']),
    # headings
    'part_size': f2(g['part_title'][0]['size']), 'part_base': f2(g['part_title'][0]['base']),
    'halacha_size': f2(float(next(iter(g['halacha_titles']['size'])))),
    'halacha_gap_above': f2(med(g['halacha_titles']['gap_above'])),
    'halacha_gap_above_min': f2(g['halacha_titles']['gap_above']['min']),
    'halacha_gap_below': f2(med(g['halacha_titles']['gap_below'])),
    'siman_size': f2(float(next(iter(g['siman_headings']['size'])))),
    'siman_diamond_size': f2(float(next(iter(g['siman_headings']['flanking_glyph_size'])))),
    'qbox_w': f2(med(qb['width'])),
    'qbox_side': f"{med(qb['x0_from_block_L']['odd']):.2f} בעמוד אי-זוגי ו-{med(qb['x0_from_block_L']['even']):.2f} בזוגי",
    'qbox_pad_right': f2(med(qb['pad_right_bp'])), 'qbox_pad_left': f2(med(qb['pad_left_bp'])),
    'qbox_top_gap': f2(med(qb['box_top_minus_siman_baseline'])),
    'qbox_bottom_gap': f2(med(qb['first_answer_base_minus_box_bottom'])),
    'qbox_lines': ', '.join(f'{k} שורות ב-{v} תיבות' if int(k) > 1 else f'שורה אחת ב-{v} תיבות'
                            for k, v in sorted(qb['lines_per_box'].items(), key=lambda kv: int(kv[0]))),
    'title_frame_x0': f2(title_x0), 'title_frame_x1': f2(title_x1),
    'title_frame_y0': f2(title_y0), 'title_frame_y1': f2(title_y1),
    'toc_first_base': f2(g['toc']['per_page'][0]['top_baseline']),
    'toc_last_base': f2(g['toc']['per_page'][-1]['bottom_baseline']),
    'toc_lines': str(toc_lines_total),
    # typography
    'font_table': '\n'.join(T.font_table(manifest)),
    'bold_chars': f'{bold_chars:,}',
    'size_table': '\n'.join(size_tbl),
    'gap_med': gap_med, 'gap_p90': gap_p90, 'gap_p99': gap_p99, 'gap_max': gap_max,
    'chars_per_line': chars_per_line, 'red_gap_med': red_gap_med, 'em_bp': f2(em_bp),
    'opener_size': f2(g['openers']['odd:right']['size']['0.5']), 'opener_count': str(opener_count),
    'opener_gap': opener_gap, 'opener_gap_max': f'{1.5 * float(opener_gap):.2f}',
    'paren_size': f2(10.20 * PT_BP), 'paren_chars': f"{next(c['chars'] for c in census if abs(c['size'] - 10.16) < 0.005):,}",
    'gershayim_chars': gershayim_chars, 'geresh_chars': geresh_chars,
    'title_size': f2(title_xc and next(l['size'] for l in g['title_page']['text_lines'] if l['font'].endswith('-Bold') and l['size'] > 30)),
    'title_center_x': f2(title_xc[len(title_xc) // 2]),
    'heading_table': '\n'.join(T.heading_table(inv_use)),
    'hdr_book_size': f2(float(next(iter(hdr['odd']['sizes']['book'])))),
    'hdr_halacha_size': f2(float(next(iter(hdr['odd']['sizes']['halacha'])))),
    # ornaments
    'orn_w': f2(med(orn['x_extents_x1_bp']) - med(orn['x_extents_x0_bp'])),
    'orn_count': str(orn['ornaments_on_body_pages']),
    'orn_gap_above': f2(med(orn['top_of_diamond_minus_last_text_baseline_bp'])),
    'orn_gap_below': f2(med(orn['bottom_of_diamond_to_next_siman_baseline_bp'])),
    'orn_top_count': str(len(orn['at_page_top_pages'])),
    'orn_top_pages': ', '.join(str(p) for p in orn['at_page_top_pages']),
}
assert '{{' not in '\n'.join(size_tbl)


UNKNOWN = set()


def fill(lines):
    """Substitute {{key}} from V; unknown keys are recorded and left in place,
    so that one run reports every missing value at once (checked in SELF-CHECK)."""
    out = []
    for ln in lines:
        def rep(m):
            k = m.group(1)
            if k not in V:
                UNKNOWN.add(k)
                return m.group(0)
            return str(V[k])
        out.append(re.sub(r'\{\{(\w+)\}\}', rep, ln))
    return out


def lines_of(key):
    return f"main/build.js:{LINES[key]}"


# ------------------------------------------------------ real excerpt of book.tex for 4.1.14
i = next(k for k, l in enumerate(tex_lines) if l.startswith('\\simanheader{sim:1}'))
k0 = max(k for k in range(0, i) if tex_lines[k].startswith('\\setHalachaTab{'))
j = next(k for k in range(i, len(tex_lines)) if tex_lines[k].startswith('\\end{multicols}'))
block = tex_lines[k0:j + 2]
pars = [k for k, l in enumerate(block) if l.startswith('\\torahpar{') or l.startswith('\\torahshortpar{')]
if len(pars) > 3:
    cut_a, cut_b = pars[2], pars[-1]
    block = block[:cut_a + 1] + ['% … חלק מפסקאות התשובה של סימן א הושמט בדוגמה זו בלבד'] + block[cut_b:]
excerpt = [l if len(l) <= 400 else l[:397] + '…%' for l in block]

# ------------------------------------------------------------------ provenance data
blobs = {f: git('rev-parse', f'main:{f}') for f in ('build.js', 'book.pdf', 'book.tex', 'config.json', 'qa-report.json')}
book_pdf_sha = sha256(WT / 'book.pdf')
assert book_pdf_sha == geo['pdf_sha256'], 'measured PDF is not the working copy book.pdf'
book_tex_sha = sha256(WT / 'book.tex')
assert blobs['book.tex'] == '94743739073bde08d426eef8ae18f087faf05c27', 'working copy book.tex is not the committed one'
head_before = git('rev-parse', 'HEAD')
branch = git('rev-parse', '--abbrev-ref', 'HEAD')
assert branch == '2.0.0RED', branch
n_lines_build = len(open(WT / 'build.js', encoding='utf-8').read().splitlines())
n_pages = g['pages']
pg = g['pages_by_kind']

# =========================================================================== SPEC MD
title_rows = [
    '# TorahTypeset — מפרט התנהגות המנוע הישן (LuaLaTeX / MiKTeX)',
    '',
    'מסמך זה הוא תוצר שלב 4 בתוכנית השחזור (`TORAH_TYPESET_2_0_0RED_RECOVERY_PLAN_HE.md`, סעיף 4). הוא מתאר, לפי קריאת הקוד ולפי מדידת ה-PDF, מה עושה הכלי הישן — כדי שאפשר יהיה לשפוט את המנוע החדש (RED) מול התנהגות ידועה ולא מול רושם כללי.',
    '',
    '| | |',
    '|---|---|',
    '| שלב | 4 מתוך 14 |',
    f'| ענף | `{branch}`; ה-HEAD שקדם ל-commit של שלב זה: `{head_before}` |',
    '| תאריך | 2026-12-14 |',
    f'| המסמך שנמדד | `main:book.pdf` — {n_pages} עמודים, {page_w:.2f}×{page_h:.2f} bp; blob `{blobs["book.pdf"][:12]}`; SHA-256 `{book_pdf_sha}` |',
    f'| קוד שנקרא | `main:build.js` ({n_lines_build} שורות; blob `{blobs["build.js"][:12]}`), `main:book.tex` (blob `{blobs["book.tex"][:12]}`; SHA-256 `{book_tex_sha}`), `main:config.json` (blob `{blobs["config.json"][:12]}`), `main:qa-report.json` (blob `{blobs["qa-report.json"][:12]}`) |',
    '| סביבת הבדיקה | Debian Linux; LuaHBTeX (TinyTeX) להידור מחדש לצורך בדיקה; PyMuPDF למדידה. אין בסביבה זו Windows ואין MiKTeX — ראה סעיף 6 |',
    '| דוח השלב | `reports/stage-4-report.md` |',
    '| קבצים מלווים | `spec/LEGACY_LATEX_MACRO_MAP.csv` (186 פקודות), `spec/CONFIG_SEMANTICS.csv` (73 מפתחות תצורה), `spec/GEOMETRY_AND_TYPOGRAPHY.md` (מקור האמת היחיד למידות), `spec/data/` ו-`spec/scripts/` |',
    '',
    '## 1. מטרה, היקף ואופן הקריאה',
    '',
    'המפרט עונה על שש שאלות, לפי חלוקת התוכנית: מה קורא הכלי מקובץ ה-Word ואיך הוא מסדר את הספר (4.1); אילו פקודות LaTeX הוא מפיק ומה כל אחת עושה (4.2, בקובץ הנלווה); מהן מידות העמוד והטורים (4.3); מהם הגופנים, הגדלים וכללי שבירת השורות (4.4); מהן הכותרות, הכותרת העליונה ומספור העמודים (4.5); וכיצד מודפסים הערות, תוויות, קישוטים, תוכן העניינים והמפתח (4.6). בסוף: חוזה איכות העימוד (5) ורשימת מה שלא נבדק (6).',
    '',
    'לכל טענה מוצמד אחד מארבעה סימני סטטוס, ואין להסיק מעבר להם:',
    '',
    '| סימן | משמעות |',
    '|---|---|',
    '| **נבדק בקוד** | ההתנהגות נקראה במקור (`main/build.js`), עם ציון שורות. היא לא הורצה בקונפיגורציה הזו בסביבה זו. |',
    '| **נמדד ב-PDF** | הערך נמדד בשכבת הטקסט או בציור של `main/book.pdf`, בסקריפטים השמורים ב-`spec/scripts/`. |',
    '| **לא נבדק** | לא נקרא עד הסוף או לא נמדד; הדבר מפורט בסעיף 6. |',
    '| **פגם מוכר** | התנהגות של הכלי הישן שאין לחקות אותה במנוע החדש. |',
    '',
    'הספר שנמדד הוא ספר אחד בתצורה אחת. כל סגנון אחר (עמוד נייר אחר, כותרת אחרת, הערות שוליים, טור אחד) נקרא בקוד בלבד, והוא נבדק למעשה רק בשלב 10.',
    '',
    '## 2. מקורות ומהימנות המדידה',
    '',
    'המדידה נעשתה על קובץ ה-PDF המחויב בענף `main` (בניית המחבר בסביבתו, עם MiKTeX). זהות הקובץ נקבעה לפי מזהה ה-blob במאגר ולפי חישוב SHA-256 של הקובץ הנמדד (ראו בראש המסמך). את אותו `book.tex` הידרנו מחדש ב-LuaHBTeX בשלב 2: הטקסט שהתקבל זהה ב-251 מתוך 251 עמודים, ולכן המידות שנמדדו כאן משקפות את הקוד ולא תקלה מקרית של הידור.',
    '',
    f'שלוש שיטות מדידה שימשו, והן הוצלבו: (א) מיקומי תווים וקווי בסיס בשכבת הטקסט של ה-PDF (PyMuPDF), לפי גודל, גופן ומשקל; (ב) ציורי הווקטור של ה-PDF — קווים, מסגרות ומלבנים ממולאים — למדידת תיבות, קווים וקישוטים; (ג) בדיקה שהריצה את LuaLaTeX עצמו עם אותה הקדמה וביקשה ממנו להדפיס את הערכים הפנימיים של הגיאומטריה (`spec/scripts/stage4_geometry_probe.tex`). ערכי הבדיקה: רוחב הבלוק {P["textwidth"]:.4f}pt, גובהו {P["textheight"]:.5f}pt, `\\topmargin` {P["topmargin"]:.5f}pt, `\\headheight` {P["headheight"]:.0f}pt, `\\headsep` {P["headsep"]:.0f}pt, `\\pagedir {pagedir}`, `\\bodydir {bodydir}`.',
    '',
    'חלוקת העמודים בספר שנמדד: עמוד שער אחד (עמוד 1), עמוד ריק (2), תוכן העניינים (3–8), גוף הספר (9–244) ומפתח (245–251).',
    '',
    '## 3. שלבי העיבוד בכלי הישן',
    '',
    'הטבלה נותנת את שרשרת העיבוד של `main/build.js`, כדי שכל שלב יהיה ניתן לאיתור בקוד ולהשוואה מול המנוע החדש.',
    '',
    '| # | שלב | היכן בקוד | היכן במסמך זה |',
    '|---|---|---|---|',
    '| 1 | קריאת התצורה ופרופיל הסגנון; איחוד עם ערכי ברירת המחדל | `DEFAULT_CONFIG` (build.js:15–89), `main()` (2082–2679) | 4.2 (במפתחות התצורה) |',
    '| 2 | פתיחת קובץ ה-Word, קריאת ה-XML, שליפת ריצות טקסט והערות שוליים | `parseDocx` (427–496), `extractParagraphRuns` (310–425) | 4.1.1 |',
    '| 3 | ניקוי הטקסט, סימני צד, כותרות מסומנות, סוגריים והברחה ל-LaTeX | `normalizeHebrew` (133–141), `escapeLatex` (143–150), `styleParensInLatex` (234–256) | 4.1.2, 4.1.3 |',
    '| 4 | זיהוי סוג המסמך וחומרי הפתיחה | `detectDocTypeFromName` (498–504), `extractFrontMatterDoc` (506–526) | 4.1.4, 4.1.5 |',
    '| 5 | סיווג לפי סדר השו"ע וסידור הספר | `CANONICAL_HALACHA_ORDER` (682–745), `classifyOffline` (813–845), `classifyWithGemini` (847–926) | 4.1.9 |',
    '| 6 | הפקת ציוני קטעים (במצב שול) | `generateSectionNotesOffline` (1095–1120), `generateSectionNotesWithGemini` (1156–1217) | 4.6.1 |',
    '| 7 | הגהה (אופציונלית) עם החזרת מרכאות ובדיקת שלמות | `proofreadWithGemini` (1000–1077), `restoreAndValidate` (962–989) | 4.1.10 |',
    '| 8 | הפרדת שאלה מתשובה, פסקאות משנה, מילת פתיחה | `splitQuestionAnswer` (551–618), `isSubheadPar` (620–637), `formatAnswerParagraph` (654–680) | 4.1.6, 4.1.7 |',
    '| 9 | ההקדמה: גופנים, גיאומטריה, כותרות עליונה, מאקרו | `buildLatexPreamble` (1676–2074), `buildHeaderFooterLatex` (1400–1524), `buildSimanHeaderMacro` (1526–1599) | 4.2–4.6 |',
    '| 10 | עמוד השער | `buildTitlePageLatex` (1601–1674) | 4.4.5 |',
    '| 11 | כתיבת גוף הספר, תוכן העניינים והמפתח | `main()` (2082–2679) | 4.1.12, 4.6.6, 4.6.7 |',
    '| 12 | הידור ב-LuaLaTeX ודוח איכות | `main()` (2082–2679), `qa-report.json` | 5 |',
    '',
]
parts = [title_rows]
parts.append(fill(sec_intro()))
parts.append(fill(sec_flow_example(excerpt)))
parts.append(fill(sec_geometry()))
parts.append(fill(sec_typography()))
parts.append(fill(sec_headings()))
parts.append(fill(sec_notes()))
parts.append(fill(sec_quality()))
parts.append(fill(sec_limits()))
parts.append([
    '',
    '## נספח א. הקבצים הנלווים ואיך להשתמש בהם',
    '',
    '| קובץ | תוכן | שימוש |',
    '|---|---|---|',
    '| `spec/LEGACY_LATEX_MACRO_MAP.csv` | 186 שורות: כל פקודה שמופיעה ב-`book.tex` או בהקדמתו, התחביר שלה, משמעותה, האפקט הטיפוגרפי, הייצוג המיועד ב-RED, מצב המתאם הנוכחי והראיה | בדיקת כיסוי בשלב 6 |',
    '| `spec/CONFIG_SEMANTICS.csv` | 73 מפתחות תצורה: משמעות, ברירת מחדל, ערכים אפשריים, מגבלות הממשק, יחידה והמרה, מקום בקוד, השפעה והערך שהודפס בספר | בסיס למיפוי ל-RED בשלב 5 |',
    '| `spec/GEOMETRY_AND_TYPOGRAPHY.md` | היחידות וההמרות, גדלי הנייר, השוליים לפי זוגיות, הבלוק והטורים, הכותרת העליונה, אזורי ההערות, הגופנים עם SHA-256, הנוסחאות והגבלות של כל גודל, והערכים שהודפסו בפועל | מקור האמת היחיד למידות |',
    '| `spec/data/legacy-component-geometry.json` | תוצאת המדידה הגולמית לכל רכיב | השוואות בשלבים 8–9 |',
    '| `spec/data/ui-fields.json` | שדות הממשק: תווית, סוג, אפשרויות וטווחים | תרחישי שלב 10 |',
    '| `spec/scripts/` | הסקריפטים שהפיקו את המדידות ואת המסמכים | הרצה חוזרת אחרי כל שינוי |',
    '',
    'ערכים רגישים אינם מודפסים בשום מסמך: ערך המפתח `geminiApiKey` וטקסט זכויות ברירת המחדל (שמכיל כתובת דוא"ל) מופיעים בטבלאות כטקסט מוסתר עם הפניה למקום שבו הם מוגדרים בקוד.',
    '',
])
spec_md = '\n'.join('\n'.join(p) for p in parts)
assert not re.search(r'\{\{[a-z_0-9]+\}\}', spec_md)

# =========================================================================== MACRO CSV
SPEC = REPO / 'spec'
REPORTS = REPO / 'reports'
SPEC.mkdir(exist_ok=True)
(SPEC / 'data').mkdir(exist_ok=True)
(SPEC / 'scripts').mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)
with open(SPEC / 'LEGACY_BEHAVIOR_SPEC_HE.md', 'w', encoding='utf-8') as fh:
    fh.write(tidy_tables(mask(spec_md)))

with open(SPEC / 'LEGACY_LATEX_MACRO_MAP.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(mrows[0].keys()))
    w.writeheader()
    w.writerows(masked_rows(mrows))

crows = T.config_rows(catalog, CFG, ui, BUILT, lines_of, MEASURED_KEYS)
assert len(crows) == 73
with open(SPEC / 'CONFIG_SEMANTICS.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(crows[0].keys()))
    w.writeheader()
    w.writerows(masked_rows(crows))

# ================================================================ GEOMETRY MD (template)
geom_tpl = r'''# גיאומטריה וטיפוגרפיה של הכלי הישן — מקור האמת היחיד למידות

| | |
|---|---|
| שלב | 4 מתוך 14 |
| ענף | `{{branch}}` (HEAD לפני ה-commit של השלב: `{{head_before}}`) |
| תאריך | 2026-12-14 |
| המסמך שנמדד | `main:book.pdf`, SHA-256 `{{pdf_sha}}` |
| קוד שנקרא | `main:build.js`, blob `{{blob_build}}`; `main:book.tex`, blob `{{blob_tex}}` |
| נמדד באמצעות | `spec/scripts/stage4_component_geometry.py`, `spec/scripts/stage4_geometry_probe.tex`; תוצאות גולמיות ב-`spec/data/legacy-component-geometry.json` |

כל הערכים להלן הם אחד מאלה: הגדרה בקוד (עם מקום ב-`build.js`), תוצאה של חישוב המבוצע בקוד ה-Python שבנה מסמך זה (`spec/scripts/stage4_tables.py`), או מדידה ב-PDF. כשיש הפרש בין ערך מחושב לערך שנמדד, שניהם מופיעים.

## 1. יחידות והמרות

| יחידה | הגדרה | המרה |
|---|---|---|
| נקודת TeX (pt) | 1/72.27 אינץ' | pt = {{pt_in_bp}} bp; pt = {{pt_in_px}} px |
| נקודת PostScript (bp) | 1/72 אינץ' — היחידה שבה נמדד ה-PDF | bp = {{bp_in_pt}} pt |
| סנטימטר | יחידת גיאומטריית הדף בכלי הישן | ס"מ = {{cm_in_bp}} bp = {{cm_in_pt}} pt = {{cm_in_px}} px |
| פיקסל (px) | היחידה הפנימית של המתאם של RED (96 לאינץ') | px = {{px_in_bp}} bp |
| em | גודל הגופן הנוכחי במקום שבו הוא משמש | בגוף: 1em = {{em_pt}} pt = {{em_bp}} bp; במילת הפתיחה: 1em = 13.92 pt |
| אחוז מרוחב הבלוק | `\textwidth` | 100% = {{tw_pt}} pt = {{tw_bp}} bp |

כלל שאין להפר אותו במנוע החדש: ערך נכנס ביחידה אחת ומומר פעם אחת. במתאם הנוכחי של RED ערכי `pt` של התצורה מומרים ביחס 96/72, כלומר כאילו pt הוא 1/72 אינץ'; לפי נקודת TeX יחס ההמרה לפיקסל הוא 96/72.27. הפרש: {{pt_vs_bp_pct}}%. לדוגמה: 12pt הם {{pt12_adapter_px}} px לפי המתאם ו-{{pt12_px}} px לפי נקודת TeX.

## 2. גדלי נייר ושוליים (`getActivePageDimensions`, build.js:1287–1315)

{{presets_table}}

במצב `custom`, אם `customMargins` פעיל, כל שול מוגבל בין 0.8 ל-5.0 ס"מ (build.js:1306–1310).

## 3. השוליים הפוכים לפי זוגיות העמוד

המסמך דו-צדדי (`\documentclass[10pt,twoside]{article}`), העמוד והגוף מימין לשמאל (`\pagedir {{pagedir}}`, `\bodydir {{bodydir}}`). לכן השול הפנימי (2.6 ס"מ) נמצא בימין העמוד האי-זוגי ובשמאל העמוד הזוגי, והשול החיצוני (2.4 ס"מ) להפך.

| | עמוד אי-זוגי | עמוד זוגי |
|---|---|---|
| בלוק הטקסט, משמאל לימין (bp משפת הדף) — נמדד | {{odd_block}} | {{even_block}} |
| השול השמאלי — מחושב | {{outer_bp}} bp | {{inner_bp}} bp |
| השול הימני — מחושב | {{inner_bp}} bp | {{outer_bp}} bp |
| מרכז הגיגית — נמדד | {{odd_gutter_center}} bp | {{even_gutter_center}} bp |

מידות פנימיות שדיווח LuaLaTeX בהידור בדיקה עם אותה הקדמה: `\textwidth` {{tw_pt}} pt, `\textheight` {{th_pt}} pt, `\topmargin` {{topmargin_pt}} pt, `\headheight` {{headheight_pt}} pt, `\headsep` {{headsep_pt}} pt, `\marginparwidth` {{marginparwidth_pt}} pt, `\marginparsep` {{marginparsep_pt}} pt.

## 4. בלוק הטקסט והטורים

| מידה | חישוב | ערך | נמדד |
|---|---|---|---|
| רוחב הבלוק | 18.2 − 2.6 − 2.4 = 13.2 ס"מ | {{tw_pt}} pt = {{tw_bp}} bp | {{tw_meas}} bp |
| גובה הבלוק | 25.7 − 2.6 − 2.4 = 20.7 ס"מ | {{th_pt}} pt = {{th_bp}} bp | — |
| ראש הבלוק (מראש הדף) | 1in + `\topmargin` + `\headheight` + `\headsep` | {{body_top_pt}} pt = {{body_top_bp}} bp | קו הבסיס הראשון {{first_base}} bp |
| תחתית הבלוק | ראש הבלוק + `\textheight` | {{block_bottom_pt}} pt = {{block_bottom_bp}} bp | — |
| מרווח בין טורים (`\columnsep`) | `columnSepCm` | 0.65 ס"מ = {{gap_pt}} pt = {{gap_bp}} bp | {{gap_meas}} bp |
| רוחב טור | (רוחב הבלוק − המרווח) / 2 | {{colw_pt}} pt = {{colw_bp}} bp | {{colw_meas}} bp |
| שורת הגוף הראשונה | — | — | קו בסיס {{first_base}} bp |
| מרווח בין בסיסים | `fontSize` × `lineSpacingFactor` | {{pitch_pt}} pt | {{pitch_bp}} bp |
| הגליף הנמוך ביותר | — | — | {{lowest}} bp ({{bottom_space}} bp עד תחתית הדף) |
| עובי קו מפריד בין טורים | `columnRuleWidthPt`, מוגבל 0 עד 2.0 | 0 (כבוי) | לא נמדד |
| יחס הטורים | `\raggedcolumns` (טורים מאוזנים) | — | חציון הפרש התחתיות בעמודי סוף סימן {{col_end}} bp (ערך תשעים-אחוזי {{col_end_p90}} bp); בעמודי המשך {{col_cont}} bp ({{col_cont_p90}} bp) |
| מספר טורים | `columns` | 2 | 236 מתוך 236 עמודי גוף |

סדר הקריאה: הטור הימני קודם לשמאלי. מרווח הסביבה הרב-טורית `\multicolsep` הוא 5pt (גמיש +2pt / −1pt), ו-`\premulticols` הוא 5 קווי בסיס: אם אין מקום לחמש שורות, סביבת הטורים עוברת לעמוד הבא.

## 5. הכותרת העליונה ותחתית העמוד

| מידה | ערך | מקור |
|---|---|---|
| תיבת הכותרת | `headheight=16pt`, `headsep=14pt` | build.js:1796–1797 |
| קו הבסיס של הכותרת | {{hdr_base}} bp | נמדד |
| הקו שתחתיה | עובי 0.95pt (`\headrulefill`), בגובה {{hdr_rule_y}} bp | נמדד |
| הקו, עמוד אי-זוגי | מ-{{hdr_odd_x0}} עד {{hdr_odd_x1}} bp | נמדד (חציון) |
| הקו, עמוד זוגי | מ-{{hdr_even_x0}} עד {{hdr_even_x1}} bp | נמדד (חציון) |
| הרכב, עמוד אי-זוגי | שם הספר (מודגש, {{hdr_book_pt}} pt) בקצה הפנימי; מעוין; שם ההלכה ({{hdr_hal_pt}} pt); קו ממלא; מספר העמוד (מודגש, {{hdr_book_pt}} pt) בקצה החיצוני | build.js:1467–1471 (הקו: הגדרת `\headrulefill`, 1923) |
| הרכב, עמוד זוגי | מספר העמוד בקצה החיצוני; קו; שם ההלכה; מעוין; שם הספר בקצה הפנימי | build.js:1472–1476 |
| תחתית העמוד | כבויה בספר שנמדד (`\footrulewidth` 0pt, build.js:1521). כשמופעלת: קו בסיס {{folio_base}} bp = תחתית הבלוק + `\footskip` 30pt | לא נמדד |
| עמוד השער והעמוד הריק | ללא כותרת וללא מספר (`\thispagestyle{empty}`), אך נספרים | נמדד |

## 6. אזורי ההערות

### 6.1 הערות בשול (`\torahsidemark`)

| מידה | ערך | מקור |
|---|---|---|
| רוחב תיבת ההערה | 1.6 ס"מ = {{note_w_pt}} pt = {{note_w_bp}} bp | build.js:1935–1946 |
| מרחק מקצה הבלוק | 0.28 ס"מ = {{note_gap_pt}} pt = {{note_gap_bp}} bp | נמדד {{note_gap_meas}} bp |
| צד | הצד שבו נמצא הטור של הפסקה (לפי מיקום האות הראשונה של הפסקה) | נמדד: {{note_right}} מימין לבלוק, {{note_left}} משמאלו |
| גודל ומשקל | `sectionNoteFontSizePt` (מוגבל 6 עד 11), מודגש, 78% שחור | נמדד {{note_size_bp}} bp |
| מרווח שורות | גודל + 1.5pt = {{note_pitch_pt}} pt | נמדד {{note_pitch_bp}} bp |
| יישור | אל תוך הדף | נמדד |
| מיקום אנכי | קו הבסיס של שורת ההערה הראשונה {{note_base_offset}} bp מתחת לקו הבסיס הראשון של הפסקה | נמדד |
| המרחק המזערי משפת הדף | {{note_min_edge}} bp | נמדד |
| סף אורך | הערה אוטומטית מודפסת רק אם חלפו 140 תווים מאז ההערה הקודמת (אלא אם סומנה ידנית) | build.js:2474 |

### 6.2 הערות שוליים (`\torahfn`, build.js:1903)

| מידה | ערך | מקור |
|---|---|---|
| קו ההערה | עובי 0.45pt, רוחב `footnoteRuleWidthPct`% מ-`\textwidth`; בברירת המחדל 35% = {{fnrule_pt}} pt | build.js:1700–1703 |
| יישוב הקו | `footnoteRuleAlign`: `right` — `\hrule` מימין; `center` — `\centerline` | build.js:1702–1703 |
| טקסט ההערה | `footnoteFontSizePt`, מרווח שורות ×1.28 | build.js:1910 |
| מספור | `footnoteNumbering`: רץ (`\torah@fncnt`) או מתחיל מחדש בכל סימן | build.js:1903–1905 |
| מיקום | לא נמדד: אין הערות שוליים בספר שנמדד | — |

## 7. כותרות פורצות, שער, תוכן ומפתח

| אזור | מידה | ערך |
|---|---|---|
| כותרת חלק (`\torahpart`) | עמוד חדש; מרווח 0.8 ס"מ מראש העמוד; גודל `partFontSizePt` (מוגבל 13 עד 28), מרווח שורות +5pt; 0.5 ס"מ מתחת | נמדד בעמוד 9: קו בסיס {{part_base}} bp, גודל {{part_size_bp}} bp |
| כותרת הלכה (`\torahhalacha`) | 0.5em מעל; גודל `halachaFontSizePt` (מוגבל 12 עד 24), מרווח +3.5pt; 0.35em מתחת; `\needspace{9\baselineskip}` | נמדד: גודל {{halacha_size_bp}} bp, {{halacha_gap_above}} bp מעל, {{halacha_gap_below}} bp מתחת |
| כותרת סימן (`\simanheader`) | 0.25em מעל; 14pt / 17.5pt; מעוינים בגודל `\scriptsize`; קווים באורך 1.5 ס"מ ובעובי 0.5pt; 0.65em עד השאלה; 1.2em ו-0.55em מתחת | נמדד: גודל {{siman_size_bp}} bp, מעוינים {{siman_diamond_bp}} bp |
| שמירת הכותרת עם הבאים אחריה | גובה תיבת השאלה + 6 קווי בסיס, עד 85% מגובה הבלוק; כש-`keepQuestionWithAnswer` כבוי — 8 קווי בסיס | build.js:1584–1587 |
| תיבת השאלה (`questionBoxStyle: shaded`) | רוחב 0.82 × `\textwidth` + ריווח 8pt לכל צד; רקע 6% שחור; טקסט 12pt / 16.8pt מודגש | נמדד: רוחב {{qbox_w_pt}} pt = {{qbox_w_bp}} bp; {{qbox_side_bp}} bp מכל צד |
| תיבת השאלה — ריווח פנימי | 8pt | נמדד: {{qbox_pad_right}} bp מימין, {{qbox_pad_left}} bp משמאל, {{qbox_pad_top}} bp מעל, {{qbox_pad_bottom}} bp מתחת |
| תיבת השאלה — מיקום | — | נמדד: תחתית הכותרת {{qbox_top_gap}} bp מעל תיבת השאלה; שורת התשובה הראשונה {{qbox_bottom_gap}} bp מתחתיה |
| כותרת משנה (`\torahsubhead`) | 0.85em (גמיש +3pt / −1pt) מעל; גודל ×1.08 מהגוף, מרווח שורות של הגוף; 0.25em מתחת | נמדד: גודל {{subhead_size_bp}} bp, {{subhead_gap_above}} bp מעל, {{subhead_gap_below}} bp מתחת |
| תווית קטע (`\torahinlinetag`) | 0.55em (גמיש +1pt / −0.5pt) מעל; גודל ×0.82, מרווח ×1.05; פס 2.2pt | לא נמדד (אין בספר) |
| שער (`titlePageStyle: ornate_frame`) | תיבה 0.84 × `\textwidth` על 0.82 × `\textheight`; מסגרת פנימית 0.5pt / 16pt; חיצונית 1.8pt / 5pt | מחושב: רוחב {{frame_w_pt}} pt = {{frame_w_bp}} bp, גובה {{frame_h_pt}} pt = {{frame_h_bp}} bp; נמדד: {{frame_x0}}–{{frame_x1}} bp, {{frame_y0}}–{{frame_y1}} bp |
| תוכן העניינים | כותרת 18pt / 22pt מודגשת; חלק 13.5pt / 17pt; הלכה 11.5pt / 15pt; סימן בגודל הגוף, בכניסה של 1em; `tocColumns` | נמדד: טור אחד, {{toc_pages}} עמודים, {{toc_lines}} שורות, קו בסיס ראשון {{toc_first}} bp ואחרון {{toc_last}} bp |
| מפתח | כותרת 19pt / 23pt; כותרת משנה 11.5pt / 14.5pt; `indexColumns`; טקסט 9.5pt / 13.2pt; אות 13pt / 16pt מודגשת | נמדד: שני טורים, {{idx_pages}} עמודים, {{idx_letters}} כותרות אות |

## 8. גופנים

בחירת הגופן (`buildSingleFontSpec`, build.js:258–278): מתוך הקבצים בתיקיית `fonts` נלקח הקובץ הראשון (לפי סדר מיון) ששמו מכיל את שם המשפחה ואינו מכיל "bold"; הכתיב המודגש הוא הקובץ הראשון ששמו מכיל את שם המשפחה ואת "bold". כשאין קובץ מודגש — הדגשה מלאכותית (`AutoFakeBold=2.2`). גופן כותרות נפרד (`headingFontName`) נטען רק אם הוא שונה מגופן הגוף.

{{font_table}}

**הבחנה שחובב לתעד.** הספר שנמדד הודפס ב-FontbitLivorna ובכתיב המודגש האמיתי שלו. קובץ התצורה המחויב בוחר `fontName: LivornaRegular` ו-`headingFontName: LivornaBold`, והרצת הכלי הישן עם תצורה זו (שלב 2) מדפיסה ב-Livorna עם הדגשה מלאכותית. שם המשפחה "Livorna" מתאים גם ל-FbwLivorna וגם ל-LivornaRegular. היעד למנוע החדש הוא החלטה פתוחה; ההמלצה: הגופן של הספר שנמדד, באישור חזותי בשלב 9.

## 9. נוסחאות הגדלים והגבלות (build.js:1680–1703, 1605–1606)

| גודל | נוסחה | הגבלה | ערך בספר שנבנה (pt) | נמדד (bp) |
|---|---|---|---|---|
| מרווח שורות הגוף | `fontSize` × `lineSpacingFactor` | — | {{pitch_pt}} | {{pitch_bp}} |
| מילת פתיחה | `fontSize` × `openerScale` | `openerScale` 0.95 עד 1.6 | {{opener_pt}} | {{opener_bp}} |
| רווח אחרי מילת הפתיחה | 0.48em × גודל מילת הפתיחה | — | {{opener_gap_pt}} | {{opener_gap_bp}} (בין תיבות המילים) |
| סוגריים | `fontSize` × `parenScale`; מרווח `fontSize` × (`parenScale` + 0.30) | `parenScale` 0.7 עד 1.05 | {{paren_pt}}; מרווח {{paren_skip_pt}} | {{paren_bp}} |
| כותרת משנה | `fontSize` × 1.08; מרווח של הגוף | — | {{subhead_pt}} | {{subhead_bp}} |
| כותרת חלק | `partFontSizePt`; מרווח +5pt | 13 עד 28 | {{part_pt}} / {{part_skip_pt}} | {{part_size_bp}} |
| כותרת הלכה | `halachaFontSizePt`; מרווח +3.5pt | 12 עד 24 | {{halacha_pt}} / {{halacha_skip_pt}} | {{halacha_size_bp}} |
| כותרת סימן | 14pt / 17.5pt (`decorated`, `prefix_siman`); 13.5pt / 17pt (`classic`, `boxed`) | — | 14 / 17.5 | {{siman_size_bp}} |
| הערת שול | `sectionNoteFontSizePt`; מרווח +1.5pt | 6 עד 11 | {{note_pt}} / {{note_pitch_pt}} | {{note_size_bp}} |
| תווית קטע — `bar` | `fontSize` × 0.82; מרווח ×1.05 | — | 9.84 / 12.60 | — |
| תווית קטע — `pill` | `fontSize` × 0.80; מרווח ×1.02 | — | 9.60 / 12.24 | — |
| תווית קטע — `bold` | `fontSize` × 0.84; מרווח ×1.05 | — | 10.08 / 12.60 | — |
| כותרת עליונה: שם הספר, מספר | 11.5pt / 14pt | — | 11.5 | {{hdr_book_bp}} |
| כותרת עליונה: שם ההלכה | 10.5pt / 13pt | — | 10.5 | {{hdr_hal_bp}} |
| שם הספר בשער | `titleFontSizePt`; מרווח +6pt | 22 עד 48 | {{title_pt}} / {{title_skip_pt}} | {{title_bp}} |
| הערת שוליים | `footnoteFontSizePt`; מרווח ×1.28 | — | 8.50 / 10.88 | — |
| קו הערת השוליים | `footnoteRuleWidthPct`% × `\textwidth`, עובי 0.45pt | — | {{fnrule_pt}} | — |
| מרווח בין פסקאות | `paragraphGapEm` × גודל הגוף | 0.1 עד 2.0 | {{pargap_pt}} | — |
| חלון | `windowLines` | 2 עד 4 (מעוגל) | 2 | — |
| קו בין טורים | `columnRuleWidthPt` | 0 עד 2.0 | 0 | — |

## 10. הערכים שהודפסו בפועל בספר שנבנה

{{size_table}}

## 11. פגמים מוכרים של הכלי הישן — אין לחקותם

| מספר | תיאור | ראיה |
|---|---|---|
| L-1 | קישוט הסיום של הסימן נדחק לפעמים לראש העמוד הבא, מעל כותרת הסימן החדש: {{orn_top_count}} עמודים ({{orn_top_pages}}) | `stage4_component_geometry.py`; הסיבה: המאקרו של הקישוט אינו קשור בקשר בלתי-נשבר לפסקה שלפניו (build.js:175–189) |
| L-2 | שש אזהרות "Overfull vbox" ביומן ההידור של `book.tex`, שלא נמצא להן הסבר בשלב זה | `baseline/build-reproduction-report.md` |
'''
# ------------------------------------------------ values used only by the geometry document
GV = {
    'branch': branch, 'head_before': head_before, 'pdf_sha': book_pdf_sha,
    'blob_build': blobs['build.js'], 'blob_tex': blobs['book.tex'],
    'bp_in_pt': f'{1 / PT_BP:.5f}', 'pt_in_px': f'{PT_PX * 72 / 72.27:.4f}',
    'pt12_adapter_px': f'{12 * PT_PX:.2f}', 'pt12_px': f'{12 * 96 / 72.27:.2f}',
    'em_pt': '12.00', 'tw_pt': f"{P['textwidth']:.4f}", 'tw_bp': f2(P['textwidth'] * PT_BP),
    'odd_gutter_center': f2(odd['G']), 'even_gutter_center': f2(even['G']),
    'outer_bp': f2(OUTER_CM * CM_BP), 'inner_bp': f2(INNER_CM * CM_BP),
    'tw_meas': f2(meas_tw), 'th_pt': f"{P['textheight']:.5f}", 'body_top_pt': f'{body_top_pt:.5f}',
    'body_top_bp': f2(body_top_pt * PT_BP), 'block_bottom_pt': f'{block_bottom_pt:.5f}',
    'block_bottom_bp': f2(block_bottom_bp), 'gap_pt': f2(0.65 * CM_PT), 'gap_meas': f2(odd['gutter']),
    'colw_pt': f2((P['textwidth'] - 0.65 * CM_PT) / 2), 'colw_meas': f2(odd['colw']),
    'colw_bp': f2(colw_bp), 'gap_bp': f2(colsep_bp),
    'subhead_bp': f2(12.96 * PT_BP),
    'pitch_pt': pitch_pt, 'pitch_bp': pitch_bp, 'col_end': col_balance_end, 'col_end_p90': col_balance_end_p90,
    'col_cont': col_balance_cont, 'col_cont_p90': col_balance_cont_p90,
    'hdr_base': f2(med(hdr['odd']['baseline'])), 'hdr_rule_y': f2(med(hdr['rule']['odd']['y'])),
    'hdr_odd_x0': f2(med(hdr['rule']['odd']['x0'])), 'hdr_odd_x1': f2(med(hdr['rule']['odd']['x1'])),
    'hdr_even_x0': f2(med(hdr['rule']['even']['x0'])), 'hdr_even_x1': f2(med(hdr['rule']['even']['x1'])),
    'hdr_book_pt': '11.5', 'hdr_hal_pt': '10.5', 'folio_base': f2(folio_base_bp),
    'note_w_pt': f2(1.6 * CM_PT), 'note_w_bp': f2(1.6 * CM_BP), 'note_gap_pt': f2(0.28 * CM_PT),
    'note_gap_bp': f2(med(sn['per_parity']['odd']['gap_from_block_edge'])), 'note_gap_meas': f2(med(sn['per_parity']['odd']['gap_from_block_edge'])),
    'note_right': str(bsc['odd:right_of_block'] + bsc['even:right_of_block']),
    'note_left': str(bsc['odd:left_of_block'] + bsc['even:left_of_block']),
    'note_size_bp': V['note_size'], 'note_pitch_pt': f2(9.0), 'note_pitch_bp': V['note_pitch'],
    'note_base_offset': V['note_base_offset'], 'note_min_edge': V['note_min_edge'],
    'fnrule_pt': f2(0.35 * P['textwidth']),
    'part_base': V['part_base'], 'part_size_bp': V['part_size'], 'halacha_size_bp': V['halacha_size'],
    'halacha_gap_above': V['halacha_gap_above'], 'halacha_gap_below': V['halacha_gap_below'],
    'siman_size_bp': V['siman_size'], 'siman_diamond_bp': V['siman_diamond_size'],
    'qbox_w_pt': f2(qbox_w_pt), 'qbox_w_bp': V['qbox_w'], 'qbox_side_bp': V['qbox_side'],
    'qbox_pad_right': V['qbox_pad_right'], 'qbox_pad_left': V['qbox_pad_left'],
    'qbox_pad_top': f2(med(qb['pad_top_bp'])), 'qbox_pad_bottom': f2(med(qb['pad_bottom_bp'])),
    'qbox_top_gap': V['qbox_top_gap'], 'qbox_bottom_gap': V['qbox_bottom_gap'],
    'subhead_size_bp': f2(12.96 * PT_BP), 'subhead_gap_above': f2(med(g['subheads']['gap_above'])),
    'subhead_gap_below': f2(med(g['subheads']['gap_below'])),
    'frame_w_pt': f2(frame_w_pt), 'frame_w_bp': f2(frame_w_pt * PT_BP),
    'frame_h_pt': f2(frame_h_pt), 'frame_h_bp': f2(frame_h_pt * PT_BP),
    'frame_x0': f2(title_x0), 'frame_x1': f2(title_x1), 'frame_y0': f2(title_y0), 'frame_y1': f2(title_y1),
    'toc_pages': str(len(g['toc']['pages'])), 'toc_lines': str(toc_lines_total),
    'toc_first': V['toc_first_base'], 'toc_last': V['toc_last_base'],
    'idx_pages': str(len(g['index']['pages'])), 'idx_letters': str(len(g['index']['letter_heads'])),
    'font_table': '\n'.join(T.font_table(manifest)),
    'opener_pt': '13.92', 'opener_bp': V['opener_size'],
    'opener_gap_pt': f2(0.48 * 13.92), 'opener_gap_bp': opener_gap,
    'paren_pt': '10.20', 'paren_skip_pt': f2(12 * 0.85 + 12 * 0.30), 'paren_bp': V['paren_size'],
    'subhead_pt': f2(12 * 1.08), 'part_pt': '19', 'part_skip_pt': '24.0', 'halacha_pt': '17.5', 'halacha_skip_pt': '21.0',
    'note_pt': '7.5', 'hdr_book_bp': V['hdr_book_size'], 'hdr_hal_bp': V['hdr_halacha_size'],
    'title_pt': '36', 'title_skip_pt': '42.0', 'title_bp': V['title_size'],
    'pargap_pt': f2(0.48 * 12), 'presets_table': '\n'.join(T.presets_table()),
    'size_table': '\n'.join(size_tbl), 'orn_top_count': V['orn_top_count'], 'orn_top_pages': V['orn_top_pages'],
    'em_bp': V['em_bp'], 'px_in_bp': V['px_in_bp'], 'cm_in_bp': V['cm_in_bp'], 'cm_in_pt': V['cm_in_pt'],
    'cm_in_px': f'{CM_PX:.4f}', 'pt_in_bp': V['pt_in_bp'], 'first_base': first_base, 'lowest': lowest,
    'bottom_space': bottom_space, 'th_bp': f2(th_bp), 'pagedir': pagedir, 'bodydir': bodydir,
    'topmargin_pt': f"{P['topmargin']:.5f}", 'headheight_pt': f"{P['headheight']:.0f}", 'headsep_pt': f"{P['headsep']:.0f}",
    'marginparwidth_pt': f"{P['marginparwidth']:.0f}", 'marginparsep_pt': f"{P['marginparsep']:.0f}",
    'odd_block': V['odd_block'], 'even_block': V['even_block'],
}
V.update(GV)
geom_md = '\n'.join(fill(geom_tpl.splitlines()))
with open(SPEC / 'GEOMETRY_AND_TYPOGRAPHY.md', 'w', encoding='utf-8') as fh:
    fh.write(tidy_tables(mask(geom_md)) + '\n')

# --------------------------------------------------------------------------------- copies
shutil.copy2(W4 / 'legacy-component-geometry.json', SPEC / 'data/legacy-component-geometry.json')
shutil.copy2(W4 / 'ui_fields.json', SPEC / 'data/ui-fields.json')
copied = []
for f in sorted(SCRIPTS.glob('stage4_*.py')) + [SCRIPTS / 'stage4_geometry_probe.tex', SCRIPTS / 'tt_secrets.py']:
    shutil.copy2(f, SPEC / 'scripts' / f.name)
    copied.append(f.name)

# ============================================================================ REPORT
outputs = ['spec/LEGACY_BEHAVIOR_SPEC_HE.md', 'spec/LEGACY_LATEX_MACRO_MAP.csv', 'spec/CONFIG_SEMANTICS.csv',
           'spec/GEOMETRY_AND_TYPOGRAPHY.md', 'spec/data/legacy-component-geometry.json', 'spec/data/ui-fields.json',
           'reports/stage-4-report.md'] + [f'spec/scripts/{n}' for n in copied]
report = f'''# דוח שלב 4 — מפרט התנהגות המנוע הישן

| שדה | תוכן |
|---|---|
| שלב | 4 מתוך 14 — מפרט התנהגות המנוע הישן |
| מטרה | לתעד, מתוך קריאת הקוד ומדידת ה-PDF, את כל מה שהכלי הישן עושה לספר: תוכן ומבנה, פקודות LaTeX, גיאומטריה, טיפוגרפיה, כותרות, הערות וקישוטים — כבסיס לשיפוט המנוע החדש. |
| ענף | `{branch}`; ה-HEAD שקדם ל-commit: `{head_before}` |

## קבצים שנבדקו

| קובץ | זיהוי | מה נבדק |
|---|---|---|
| `main/build.js` | blob `{blobs['build.js']}` ({n_lines_build} שורות) | קריאה מלאה של פונקציות הפלט: ברירות מחדל, בחירת גופן, גדלים נייר, כותרת עליונה, מאקרו, שער, הקדמה, גוף הספר, תוכן ומפתח |
| `main/book.tex` | blob `{blobs['book.tex']}` | הערכים שהודפסו בפועל (ההקדמה, שורות 96–370; עמוד השער, 371–402) |
| `main/book.pdf` | blob `{blobs['book.pdf']}`; SHA-256 `{book_pdf_sha}` | מדידת כל רכיב: בלוק, טורים, כותרת עליונה, כותרות, תיבות שאלה, קישוטים, הערות שול, מילות פתיחה, תוכן, מפתח, שער |
| `main/config.json` | blob `{blobs['config.json']}` | הערכים שבהם נבנה הספר (ערכים רגישים לא הודפסו) |
| `main/qa-report.json` | blob `{blobs['qa-report.json']}` | קיום הקובץ וזיהויו |
| `main/index.html` | — | שדות הממשק: תוויות, אפשרויות וטווחים (73 שדות) |
| `baseline/*` | — | תוצאי שלבים 1–3 (מלאי פקודות, קטלוג תצורה, מדידות הפריסה, קובצי גופנים) |

## קבצים ששונו

אף קובץ קיים לא שונה. נוספו: `spec/` (ארבעה מסמכים, שני קבצי נתונים וסקריפטים) ו-`reports/stage-4-report.md`.

## פקודות והרצות שבוצעו

| סקריפט (עותק ב-`spec/scripts/`) | מה עשה |
|---|---|
| `stage4_component_geometry.py` | מדידת הרכיבים ב-PDF לקובץ `spec/data/legacy-component-geometry.json` (יציאה 0, אין שגיאות) |
| `stage4_ornament_outliers.py` | איתור הקישוטים שנדחקו לראש עמוד |
| `stage4_geometry_probe.tex` | הידור בדיקה ב-LuaLaTeX שמדפיס את הערכים הפנימיים של הגיאומטריה |
| `stage4_coverage_check.py` | בדיקת כיסוי: כל פקודה במלאי וכל מפתח תצורה קיבלו תיאור |
| `stage4_ui_fields.py` | שליפת שדות הממשק מתוך `index.html` |
| `stage4_tables.py`, `stage4_spec.py` | בניית המסמכים מתוך הנתונים; כל המרת יחידה מחושבת בקוד |

## תוצרים שנוצרו

{chr(10).join('- `' + o + '`' for o in outputs)}

## ממצאים

1. **זרימת הסימנים.** {n_siman_note} במנוע RED כיום כל סימן פותח עמוד חדש.
2. **קישוט סיום נדחק.** ב-{len(orn['at_page_top_pages'])} עמודים ({V['orn_top_pages']}) קישוט הסיום של הסימן הקודם נמצא בראש העמוד, מעל כותרת הסימן החדש. זהו פגם של הכלי הישן ואין לחקות אותו.
3. **איכות היישור.** רווח בין מילים: חציון {gap_med} bp, 99% עד {gap_p99} bp, מרבי {gap_max} bp; {chars_per_line} תווים בשורה מלאה; 0 מתוך 236 עמודי גוף עם שורה מחוץ לבלוק. בפלט RED הנוכחי: חציון {red_gap_med} bp, {red_chars_per_line} תווים לשורה, {red_out_pages} עמודים עם חריגה.
4. **שוליים לפי זוגיות.** השול הפנימי {V['inner']} bp והחיצוני {V['outer']} bp, והם מתחלפים בין אי-זוגי לזוגי; הגיגית בין הטורים נמצאת ב-{V['odd_gutter_center']} bp באי-זוגי וב-{V['even_gutter_center']} bp בזוגי.
5. **כותרת עליונה.** שם הספר בקצה הפנימי, מעוין, שם ההלכה ({V['hdr_halacha_size']} bp), קו ממלא בעובי 0.95pt ומספר העמוד בקצה החיצוני. שם ההלכה הוא שמה של ההלכה האחרונה שנפתחה עד לאותו עמוד (מאקרו כותרת ההלכה מעדכן אותו); בעמודי התוכן והמפתח מופיע שמם שלהם.
6. **מספור עמודים.** בגימטריה בלי גרשיים, בכותרת העליונה; עמוד השער והעמוד הריק אינם נושאים מספר אך נספרים (העמוד השלישי הוא "ג", עמוד הגוף הראשון הוא "ט").
7. **גופן.** הספר שנמדד הודפס ב-FontbitLivorna עם כתיב מודגש אמיתי; קובץ התצורה המחויט בוחר Livorna. ההמלצה: לאמץ את הגופן שנמדד, בכפוף לאישור חזותי.
8. **מגוון הסגנונות.** כל הסגנונות שלא הודפסו בספר (שאר סגנונות השער, הכותרת העליונה, תיבת השאלה, הקישוט, הערות שוליים, טור אחד, גדלי נייר אחרים) נקראו בקוד בלבד ומסומנים "נבדק בקוד".
9. **פקודות.** 186 פקודות במלאי, ולכל אחת תיאור, ייצוג מיועד ב-RED, מצב נוכחי וראיה. 73 מפתחות תצורה תוארו עם מגבלות הממשק והערך שהודפס.
10. **תיקון בתוצרי שלב 1 (הסתרת ערך רגיש).** בדיקת הסיום של בונה המפרט מצאה שטקסט זכויות ברירת המחדל של build.js (הכולל כתובת דוא"ל) הועתק כלשונו לשישה קבצים שנוצרו בשלב 1: `audit/CONFIG_CATALOG.csv`, `audit/LEGACY_BRANCH_COMPARISON.md`, `audit/LEGACY_MACRO_INVENTORY.csv`, `audit/stage1_macro_summary.md` ושני קובצי ההבדלים `audit/diffs/build.js.main-vs-2.diff` ו-`audit/diffs/index.html.main-vs-2.diff`. שלושת מחוללי שלב 1 תוקנו במקור (מסכות בעת הכתיבה, `tt_secrets.py`), וששת הקבצים הוסתרו במקום באותה פונקציה (`stage1_mask_outputs.py`). סריקה חוזרת של 196 קובצי טקסט ב-`audit/`, `baseline/`, `reports/` ו-`spec/` אחרי התיקון: 0 קבצים מסומנים. ערך המפתח (API) לא נמצא באף קובץ בכל שלב. הערך עצמו נשאר פומבי במקורות המקוריים של המאגר (build.js, config.json) ולא שונו.

## תקלות פתוחות

| # | תקלה | השפעה | טיפול |
|---|---|---|---|
| 1 | אין בסביבה Windows ו-MiKTeX | לא ניתן להריץ כאן את התוכנה המקורית עם ממשקה; הבדיקה נעשתה על קובץ ה-PDF המחויט ועל הידור מחדש ב-LuaHBTeX | חסם מתועד; ממשיכים לשלב 5 |
| 2 | שש אזהרות Overfull vbox ביומן ההידור של `book.tex` לא הוסברו | ייתכן שקיים מקום שבו התוכן גולש בין עמודים | נבדק בשלב 9 |
| 3 | הערות שוליים בתוך טורים לא נמדדו (אין כאלה בספר) | מיקום הערות בתוך טור לא מתועד | נבדק בשלב 10 |
| 4 | החלטת הגופן לא התקבלה | משפיעה על מילות פתיחה, כותרות ורוחב שורות | מוכרעת בשלב 9 |
| 5 | הפרש שימור התוכן 2383 → 2109 פסקאות | אינו בתחום שלב זה | נחקר בשלב 7 |

## מה הוכח

- מהימנות המקור: ה-PDF שנמדד הוא הקובץ המחויט ב-`main` (blob ו-SHA-256), ואת `book.tex` שלו הידרנו מחדש ב-LuaHBTeX עם טקסט זהה ב-251 מתוך 251 עמודים (שלב 2).
- המידות של בלוק הטקסט, הטורים, הכותרת העליונה, הכותרות, תיבות השאלה, הקישוטים, הערות השול, מילות הפתיחה, התוכן, המפתח והשער — נמדדו ב-PDF והוצלבו מול החישוב מתוך הקוד; ההפרש בין מחושב לנמדד קטן מ-0.6bp בכל הרכיבים שנבדקו (רוחב בלוק, רוחב טור, גיגית, רוחב תיבת שאלה, מסגרת השער, {len(size_tbl) - 2} גדלים).
- התנהגות הקוד לכל פקודה ולכל מפתח תצורה תועדה עם הפניה לשורה.

## מה לא הוכח

- שהמנוע החדש מסוגל להפיק עימוד כזה — זו מטרת שלבים 8 עד 11.
- שהתנהגות הכלי בסגנונות שלא הודפסו תואמת את הקריאה בקוד; היא נבדקה בקוד בלבד.
- שהידור ב-MiKTeX (סביבת המחבר) וב-LuaHBTeX נותנים מידות זהות בכל גופן; ההשוואה נעשתה על הטקסט בלבד.
- את סיבתן של שש אזהרות ה-Overfull vbox.

## החלטת מעבר

**PASS — מותר לעבור לשלב 5** (מיפוי התצורה ל-RED). התנאי למעבר — מפרט שלם של ההתנהגות בתצורת הספר שנמדד, עם רשימה מפורשת של מה שנבדק בקוד בלבד — מתקיים. הסעיפים שנבדקו בקוד בלבד חוזרים לבדיקה בשלב 10.

הערך של שדות התוכן של הדוח מחושבים בקוד הבונה (`spec/scripts/stage4_spec.py`).
'''
with open(REPORTS / 'stage-4-report.md', 'w', encoding='utf-8') as fh:
    fh.write(tidy_tables(mask(report)))

# ========================================================================== SELF-CHECK
assert not UNKNOWN, f'placeholders without a value: {sorted(UNKNOWN)}'
bad = []
for rel in outputs:
    txt = (REPO / rel).read_text(encoding='utf-8-sig')
    for label in S.scan_text(txt, SECRETS):
        bad.append((rel, label))
    if rel.endswith('.md') and re.search(r'\{\{[a-z_0-9]+\}\}', txt):
        bad.append((rel, 'unfilled placeholder'))
    is_script = rel.endswith(('.py', '.tex'))   # scripts legitimately contain these words as literals
    if not is_script:
        for pat in ('\ufffd', 'TODO', 'XXX', '【', 'NaN'):
            if pat in txt:
                bad.append((rel, pat))
        if stray_undefined(txt):
            bad.append((rel, 'undefined'))
assert not bad, bad
for name, rows_, req in (('LEGACY_LATEX_MACRO_MAP.csv', mrows, ('פקודה', 'משמעות בתוכנית', 'סטטוס בדיקה')),
                         ('CONFIG_SEMANTICS.csv', crows, ('configKey', 'משמעות למשתמש', 'ערך ברירת מחדל בקוד (DEFAULT_CONFIG)'))):
    for r in rows_:
        for col in req:
            assert str(r[col]).strip(), (name, r.get('configKey') or r.get('פקודה'), col)

print('spec lines:', spec_md.count('\n') + 1, '| geometry lines:', geom_md.count('\n') + 1)
print('macro rows:', len(mrows), '| config rows:', len(crows), '| built-from-tex keys:', len(BUILT))
print('size table rows:', len(size_tbl) - 2, '| unexplained sizes:', len(unexplained))
print('sensitive values scanned:', len(SECRETS), '| flagged:', len(bad))
print('copied scripts:', len(copied))
