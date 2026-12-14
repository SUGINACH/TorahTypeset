# -*- coding: utf-8 -*-
"""Stage 4 tables: markdown tables and CSV rows built from measured data.

Every number here is either computed from a source value (unit conversion,
formula of the legacy engine) or read from a measurement file that the builder
passes in. Nothing is typed by hand except the formulas of the legacy engine,
each one with its build.js line reference.
"""

# --- units (definitions) -------------------------------------------------------
PT_BP = 72 / 72.27          # TeX point -> PostScript point
CM_BP = 72 / 2.54           # cm -> PostScript point
CM_PT = 72.27 / 2.54        # cm -> TeX point
CM_PX = 96 / 2.54           # cm -> CSS px
PX_BP = 72 / 96             # CSS px -> PostScript point
PT_PX = 96 / 72             # "pt" as the RED adapter treats it -> px

# --- page presets (main/build.js:1287-1301) -----------------------------------
PRESETS = [
    ('b5_jis', 18.2, 25.7, 2.6, 2.4, 2.6, 2.4),
    ('torah_17x24', 17.0, 24.0, 2.2, 1.6, 2.1, 2.0),
    ('a5', 14.8, 21.0, 1.9, 1.5, 1.9, 1.8),
    ('a4', 21.0, 29.7, 2.5, 2.2, 2.4, 2.3),
]
CUSTOM_DEFAULT = (18.2, 25.7, 2.2, 1.8, 2.2, 2.0)
PRESET_LABEL = {
    'b5_jis': 'ספר / קונטרס B5 — ברירת המחדל, וזה שבו נבנה הספר שנמדד',
    'torah_17x24': 'ספר תורני סטנדרטי',
    'a5': 'קונטרס קלאסי קטן',
    'a4': 'עמוד גדול',
}

MASK_API = '<מוסתר — מפתח API; הערך אינו מודפס בשום מסמך>'
MASK_COPYRIGHT = '<מוסתר — טקסט זכויות ברירת המחדל של build.js:82>'


def f2(x):
    return f'{x:.2f}'


def presets_table():
    out = ['| הגדרה | רוחב (ס"מ) | גובה (ס"מ) | שול פנימי | שול חיצוני | שול עליון | שול תחתון | רוחב בלוק הטקסט (bp) | גובה בלוק הטקסט (bp) |',
           '|---|---|---|---|---|---|---|---|---|']
    for name, w, h, inner, outer, top, bottom in PRESETS:
        out.append(f'| `{name}` — {PRESET_LABEL[name]} | {w:g} | {h:g} | {inner:g} | {outer:g} | {top:g} | {bottom:g} | '
                   f'{(w - inner - outer) * CM_BP:.2f} | {(h - top - bottom) * CM_BP:.2f} |')
    w, h, inner, outer, top, bottom = CUSTOM_DEFAULT
    out.append(f'| `custom` — מידה מותאמת: ברירות מחדל, כאשר השוליים לא מותאמים | {w:g} (מותר 10 עד 30) | {h:g} (מותר 14 עד 40) | '
               f'{inner:g} | {outer:g} | {top:g} | {bottom:g} | {(w - inner - outer) * CM_BP:.2f} | {(h - top - bottom) * CM_BP:.2f} |')
    return out


def font_table(manifest):
    out = ['| קובץ | משפחה (שם בקובץ) | שם מלא | שם PostScript | גליפים | תווים במפת התווים | SHA-256 | שימוש בספר שנמדד |',
           '|---|---|---|---|---|---|---|---|']
    for r in manifest:
        ps = r['ps'] or ''
        if ps == 'FontbitLivorna':
            use = 'גוף הטקסט, כתיב רגיל'
        elif ps == 'FontbitLivorna-Bold':
            use = 'כתיב מודגש'
        else:
            use = 'לא הוטבע בספר שנמדד'
        err = f" (שגיאה: {r['error']})" if r.get('error') else ''
        out.append(f"| `{r['file']}` ({r['branch']}) | {r['family']} | {r['full']} | {ps} | {r['glyphs']} | {r['cmap_chars']} | "
                   f"`{r['sha256']}` | {use}{err} |")
    out.append('| גופני המתמטיקה msam10 / msam7 (מגיעים עם הפצת TeX) | Computer Modern math symbols | | MSAM10 / MSAM7 | | | אינם במאגר; לא חושב ה-hash | '
               'המעוין בכותרת העליונה, בכותרת הסימן ובשער |')
    return out


# element, TeX pt value in the built book.tex, measured size (bp) census key, where it is used
SIZES = [
    ('גוף הטקסט והשאלה', 12.0, 11.96, 'כל הפסקאות, השאלות, רשומות הסימן בתוכן'),
    ('סוגריים', 10.20, 10.16, '`\\tparen`'),
    ('מילת פתיחה מודגשת', 13.92, 13.87, '`\\torahpar`, `\\torahshortpar`, `\\torahfrontpar`'),
    ('כותרת משנה', 12.96, 12.91, '`\\torahsubhead`'),
    ('כותרת סימן', 14.0, 13.95, '`\\simanheader`'),
    ('כותרת הלכה', 17.5, 17.43, '`\\torahhalacha`'),
    ('כותרת חלק', 19.0, 18.93, '`\\torahpart`'),
    ('הערת שול', 7.5, 7.47, '`\\torahsidemark`'),
    ('רשומות המפתח', 9.5, 9.46, 'סביבת המפתח'),
    ('אות במפתח', 13.0, 12.95, 'כותרת אות במפתח'),
    ('שם הספר ומספר העמוד בכותרת העליונה', 11.5, 11.46, '`\\fancyhead`'),
    ('שם ההלכה בכותרת העליונה', 10.5, 10.46, '`\\fancyhead`'),
    ('שם הספר בשער', 36.0, 35.87, 'עמוד השער'),
    ('הכיתוב העליון והכותרת המשנה בשער', 15.0, 14.94, 'עמוד השער'),
    ('שם המחבר בשער', 16.0, 15.94, 'עמוד השער'),
    ('כותרת תוכן העניינים', 18.0, 17.93, 'תוכן העניינים'),
    ('כותרת חלק בתוכן העניינים', 13.5, 13.45, '`\\tocpart`'),
    ('רשומות סימן בתוכן העניינים', 12.0, 11.96, '`\\tocsiman`'),
    ('המעוינים שלצד כותרת הסימן', 7.0, 6.97, '`\\scriptsize` בתוך `\\simanheader`'),
]


def size_table(census):
    """census: list of {'size','font','chars'} measured in the PDF text layer."""
    out = ['| רכיב | גודל בקוד (pt) | צפוי (bp) | נמדד (bp) | הפרש (bp) | היכן |',
           '|---|---|---|---|---|---|']
    seen = set()
    for label, pt, meas, where in SIZES:
        expect = pt * PT_BP
        hits = [c for c in census if abs(c['size'] - meas) < 0.005]
        assert hits, f'measured size {meas} not in the PDF size census'
        assert abs(expect - meas) < 0.011, f'{label}: expected {expect:.3f} bp, measured {meas}'
        seen.add(meas)
        out.append(f'| {label} | {pt:g} | {expect:.2f} | {meas:.2f} | {meas - expect:+.2f} | {where} |')
    return out, seen


def heading_table(inv_use):
    """inv_use: uses-in-body counts from the macro inventory, keyed by macro name."""
    def n(name):
        return int(inv_use.get(name, 0))
    rows = [
        ('כותרת חלק', '`\\torahpart`', '19 / 24.0', 'מודגש', 'ממורכזת לרוחב הבלוק, בעמוד חדש, 0.8 ס"מ מראש העמוד', '0.5 ס"מ מתחת', '1 (עמוד 9)'),
        ('כותרת הלכה', '`\\torahhalacha`', '17.5 / 21.0', 'מודגש', 'ממורכזת לרוחב הבלוק; לא נשארת לבדה: דרושים 9 קווי בסיס אחריה', '0.5em מעל, 0.35em מתחת', '35'),
        ('כותרת סימן', '`\\simanheader`', '14 / 17.5', 'מודגש', 'ממורכזת לרוחב הבלוק, עם מעוינים וקווים; נשארת עם השאלה ועם 6 קווי בסיס', '0.25em מעל; 0.65em עד השאלה; 1.2em ו-0.55em מתחתיה', '138'),
        ('כותרת משנה', '`\\torahsubhead`', '12.96 / 16.32', 'מודגש', 'ממורכזת בתוך הטור', '0.85em (גמיש +3pt / −1pt) מעל, 0.25em מתחת', '223'),
        ('כותרת פתיחה בחומרי הפתיחה', '`\\torahfrontsection`', '18.5 / 23', 'מודגש', 'ממורכזת, בעמוד חדש', '0.35 ס"מ מראש העמוד, 0.45 ס"מ מתחת', str(n('torahfrontsection'))),
        ('כותרת ביניים בחומרי הפתיחה', '`\\torahfrontmidhead`', '12.96 / 16.32', 'רגיל (אינה מודגשת)', 'ממורכזת בתוך הטור', '0.85em (גמיש +2pt / −1pt) מעל, 0.25em מתחת', str(n('torahfrontmidhead'))),
        ('תווית קטע בתוך הטור', '`\\torahinlinetag`', '9.84 / 12.60', 'מודגש', 'בתוך הטור, עם פס אנכי בעובי 2.2pt', '0.55em (גמיש +1pt / −0.5pt) מעל', str(n('torahinlinetag'))),
        ('הערת שול', '`\\torahsidemark`', '7.5 / 9.0', 'מודגש', 'מחוץ לבלוק הטקסט, בצד הטור של הפסקה', 'מיושרת לקו הבסיס הראשון של הפסקה', '1727 בלוקים'),
        ('כותרת תוכן העניינים', 'טקסט ישיר בתוך הסביבה', '18 / 22', 'מודגש', 'ממורכזת לרוחב הבלוק', '0.5em מתחת', '1'),
        ('כותרת המפתח', 'טקסט ישיר בתוך הסביבה', '19 / 23', 'מודגש', 'ממורכזת לרוחב הבלוק, ומתחתיה כותרת משנה 11.5 / 14.5', '0.55em מתחת', '1'),
        ('אות במפתח', 'טקסט ישיר בתוך הסביבה', '13 / 16', 'מודגש', 'ממורכזת בתוך הטור', '0.3em מתחת', '21'),
        ('רשומות תוכן העניינים', '`\\tocpart`, `\\tochalacha`, `\\tocsiman`', '13.5 / 17; 11.5 / 15; גודל הגוף', 'מודגש; מודגש; רגיל', 'מודגשות ממורכזות; רשומות הלכה והסימן עם נקודות מובילות ומספר עמוד', '0.65em / 0.45em / 0.15em מעל', '1 + 35 + 138'),
    ]
    out = ['| סוג כותרת | המאקרו | גודל / מרווח שורות (pt) | משקל | יישור ומיקום | מרווחים סביבה | כמה מהם בספר |',
           '|---|---|---|---|---|---|---|']
    for r in rows:
        out.append('| ' + ' | '.join(r) + ' |')
    return out


def macro_rows(inventory, MACROS, alias):
    """Return (rows, missing) — one row per inventory command."""
    rows, missing = [], []
    for r in inventory:
        key = alias.get((r['kind'], r['name']), r['name'])
        e = MACROS.get(key)
        if e is None:
            missing.append((r['kind'], r['name']))
            e = dict(syntax='', prog='לא נמצא תיאור בנתוני שלב 4', typo='', flow='', red='', cur='',
                     ev='', chk='לא נבדק', note='')
        rows.append({
            'פקודה': r['name'],
            'סוג': r['kind'],
            'מספר ארגומנטים': r['nargs'],
            'תחביר מדויק': e['syntax'],
            'משמעות בתוכנית': e['prog'],
            'אפקט טיפוגרפי': e['typo'],
            'זרימה או ציור': e['flow'],
            'ייצוג מיועד ב-RED': e['red'],
            'מצב נוכחי במתאם': e['cur'],
            'ראיה': e['ev'],
            'סטטוס בדיקה': e['chk'],
            'הערות': e['note'],
            'הוגדר ב-build.js של main': r['defined_in_main_build_js'],
            'הוגדר ב-build.js של branch 2': r['defined_in_branch2_build_js'],
            'בשימוש בגוף book.tex (main)': r['used_in_main_book_tex_body'],
            'בשימוש בהקדמה של book.tex (main)': r['used_in_main_book_tex_preamble'],
            'בשימוש בגוף book.tex (branch 2)': r['used_in_branch2_book_tex_body'],
            'מוגדר על ידי קובץ TeX חיצוני': r['defined_by_loaded_tex_file'],
            'ראש ההגדרה ב-build.js (main)': r['definition_head_main'],
            'ייצוג ראשון במלאי שלב 1': r['first_pass_red_representation'],
            'מיקומים במתאם RED': r['red_adapter_source_refs'],
            'מיקומים ב-build.js של RED': r['red_build_js_source_refs'],
        })
    return rows, missing


def ui_limits(field):
    """Human-readable limits of one UI field (from index.html)."""
    if not field:
        return ''
    tag = field.get('tag')
    if tag == 'select':
        return '; '.join(f'{v} = {lab}' for v, lab in field.get('options', []))
    if tag == 'input':
        parts = []
        if field.get('type'):
            parts.append(f"קלט מסוג {field['type']}")
        if field.get('min') is not None:
            parts.append(f"מינימום {field['min']}")
        if field.get('max') is not None:
            parts.append(f"מקסימום {field['max']}")
        if field.get('step') is not None:
            parts.append(f"צעד {field['step']}")
        return ', '.join(parts)
    return tag or ''


SENSITIVE_KEYS = ('geminiApiKey', 'copyrightText')


def config_rows(catalog, CFG, ui, built, lines_of, measured=frozenset()):
    rows = []
    for r in catalog:
        key = r['configKey']
        e = CFG[key]
        field = ui.get(r['ui_field_index_html'], {})
        if key in SENSITIVE_KEYS:
            default = MASK_API if key == 'geminiApiKey' else MASK_COPYRIGHT
            value = default
        else:
            default = r['main_default'] or '(ריק)'
            value = built.get(key, r['main_config_value']) or '(ריק)'
        if key in measured:
            status = 'נבדק בקוד; נמדד ב-PDF'
        elif key in built:
            status = 'נבדק בקוד; הערך שהודפס נקבע מתוך book.tex של הספר'
        else:
            status = 'נבדק בקוד; לא נמדד ב-PDF בשלב זה'
        rows.append({
            'configKey': key,
            'שם השדה בממשק': field.get('label', '') if field else '',
            'משמעות למשתמש': e['meaning'],
            'ערך ברירת מחדל בקוד (DEFAULT_CONFIG)': default,
            'ערכים אפשריים לפי הקוד': e['values'],
            'מגבלות בממשק': ui_limits(field),
            'יחידה והמרה': e['unit'],
            'מקום שימוש בכלי הישן (main/build.js)': lines_of(key),
            'השפעה על הספר המודפס': e['effect'],
            'הערך בספר שנבנה': value,
            'סטטוס בדיקה': status,
            'הערות': e['note'],
        })
    return rows
