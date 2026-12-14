#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 3 — atlas of the mandatory sample pages of the legacy book (plan §3.2–3.3).

Every sample page is chosen by evidence from the measured data (page metrics,
elements, text segments), never by eye. Each page is rendered at one uniform
resolution (200 DPI), its reading-order text and its segments with coordinates
are saved next to it, and an index records for every page: id, PDF page, page
type, special typographic features, files, key metrics and quality notes (what
is right in the old book and what must not happen in the new engine).

Usage: stage3_atlas.py <pdf> <metrics-dir> <label> <out-dir>
  <metrics-dir> must contain the outputs of stage3_legacy_metrics.py for <label>.
"""
import csv
import gzip
import json
import os
import re
import statistics
import sys

import fitz
from PIL import Image

PDF, MDIR, LABEL, OUT = sys.argv[1:5]
DPI = 200
os.makedirs(OUT, exist_ok=True)
for d in ("renders", "text", "lines", "sheets"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)


# ------------------------------------------------------------------ load data
metrics = {int(r["page"]): r for r in csv.DictReader(open(os.path.join(MDIR, f"{LABEL}-page-metrics.csv"), encoding="utf-8-sig"))}
summary = json.load(open(os.path.join(MDIR, f"{LABEL}-summary.json"), encoding="utf-8"))
segs = {}
with gzip.open(os.path.join(MDIR, f"{LABEL}-lines.csv.gz"), "rt", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        segs.setdefault(int(r["page"]), []).append(r)
elements = {}
for r in csv.DictReader(open(os.path.join(MDIR, f"{LABEL}-elements.csv"), encoding="utf-8-sig")):
    elements.setdefault(int(r["page"]), []).append(r)
reading = {}
cur = None
for line in open(os.path.join(MDIR, f"{LABEL}-reading-order.txt"), encoding="utf-8"):
    m = re.match(r"=== page (\d+) \|", line)
    if m:
        cur = int(m.group(1))
        reading[cur] = []
    if cur is not None:
        reading[cur].append(line.rstrip("\n"))

GEM = {"א": 1, "ב": 2, "ג": 3, "ד": 4, "ה": 5, "ו": 6, "ז": 7, "ח": 8, "ט": 9, "י": 10, "כ": 20, "ל": 30, "מ": 40, "נ": 50,
       "ס": 60, "ע": 70, "פ": 80, "צ": 90, "ק": 100, "ר": 200, "ש": 300, "ת": 400}


def gem(s):
    return sum(GEM[c] for c in s if c in GEM)


def col(p, zone):
    return [s for s in segs.get(p, []) if s["zone"] == zone]


def count_lines(p, below=None, above=None):
    """number of printed body lines (distinct baselines, 2bp apart) below / above a baseline"""
    ys = sorted(float(s["baseline"]) for z in ("right", "left") for s in col(p, z))
    n, last = 0, None
    for v in ys:
        if (below is not None and v <= below) or (above is not None and v >= above):
            continue
        if last is None or v - last > 2.0:
            n += 1
        last = v
    return n


def lines_after(p, y):
    return count_lines(p, below=y)


def small_parens(r):
    m = re.search(r"small_parens:(\d+)ch", r["features"])
    return int(m.group(1)) if m else 0


def fnum(v, nd=1):
    return f"{float(v):.{nd}f}"


# ------------------------------------------------------- siman list from the PDF
heads = [(int(r["page"]), float(r["baseline_y"]), r["text"]) for r in
         sorted((r for rs in elements.values() for r in rs if r["kind"] == "siman_heading"), key=lambda r: (int(r["page"]), float(r["baseline_y"])))]
orns = [(int(r["page"]), float(r["baseline_y"])) for r in
        sorted((r for rs in elements.values() for r in rs if r["kind"] == "ornament"), key=lambda r: (int(r["page"]), float(r["baseline_y"])))]
simanim = []
for p, y, t in heads:
    o = next(((op, oy) for op, oy in orns if op > p or (op == p and oy > y)), None)
    letter = re.sub(r"^[♦◆●•]*\s*סימן\s*", "", t).strip()
    simanim.append({"no": gem(letter), "letter": letter, "page": p, "y": y, "end_page": o[0] if o else None,
                    "qbox_lines": int(metrics[p]["question_box_lines"]),
                    "lines_on_first_page": lines_after(p, y)})
numbers = [s["no"] for s in simanim]
assert numbers == list(range(1, len(simanim) + 1)), f"siman numbering is not 1..N: {numbers[:20]}"
for s in simanim:
    s["pages"] = s["end_page"] - s["page"] + 1 if s["end_page"] else None
    s["first_on_page"] = not any(float(x["baseline"]) < s["y"] for x in segs[s["page"]] if x["zone"] in ("right", "left"))
    s["answer_lines"] = sum(int(metrics[q]["right_lines"]) + int(metrics[q]["left_lines"]) for q in range(s["page"], s["end_page"] + 1)) \
        - count_lines(s["page"], above=s["y"])

body_pages = [p for p, r in metrics.items() if r["kind"] == "body"]
toc_pages = sorted(p for p, r in metrics.items() if r["kind"] == "toc")
index_pages = sorted(p for p, r in metrics.items() if r["kind"] == "index")
blank_pages = sorted(p for p, r in metrics.items() if r["kind"] == "blank")
title_pages = sorted(p for p, r in metrics.items() if r["kind"] == "title")

# ------------------------------------------------------------- page selection
sel = {}


def pick(key, **kw):
    sel[key] = kw


pick(1, pages=title_pages[:1], slug="title-page", type_he="עמוד שער ראשי",
     why="העמוד היחיד בספר שסווג כשער: מסגרת כפולה מצוירת ושם הספר בגודל 36pt")
pick(2, pages=blank_pages[:1], slug="blank-after-title", type_he="עמוד ריק אחרי השער",
     why=f"העמוד היחיד ללא טקסט וללא קווים (עמודים ריקים בספר: {blank_pages})")
part = [p for p in body_pages if any(e["kind"] == "part_title" for e in elements.get(p, []))]
pick(3, pages=part[:1], slug="part-opener", type_he="עמוד כותרת חלק",
     why=f"העמוד היחיד עם כותרת חלק (19pt) בגוף הספר; עמודים כאלה: {part}")
hal = [p for p in body_pages if p not in part and any(e["kind"] == "halacha_title" and float(e["baseline_y"]) < 120 for e in elements.get(p, []))]
hal.sort(key=lambda p: min(float(e["baseline_y"]) for e in elements[p] if e["kind"] == "halacha_title"))
pick(4, pages=hal[:1], slug="halacha-start", type_he="תחילת הלכה",
     why=f"עמוד שנפתח בכותרת הלכה (17.5pt) סמוך לראש העמוד; {len(hal)} עמודים כאלה, נבחר העמוד שבו הכותרת הגבוהה ביותר")
qmode = statistics.mode(int(metrics[s["page"]]["question_box_lines"]) for s in simanim if s["first_on_page"])
cands = [s for s in simanim if s["first_on_page"] and int(metrics[s["page"]]["question_box_lines"]) == qmode
         and int(metrics[s["page"]]["left_lines"]) > 0]
typ = sorted(cands, key=lambda s: abs(s["page"] - statistics.median([c["page"] for c in cands])))[0]
pick(5, pages=[typ["page"]], slug="siman-typical", type_he="פתיחת סימן טיפוסית",
     why=f"סימן {typ['letter']} בראש העמוד, עם שאלה בת {qmode} שורות (המספר השכיח ביותר בספר) ושני טורי תשובה מתחתיה")
long_q = max(simanim, key=lambda s: (int(metrics[s["page"]]["question_box_lines"]), -s["page"]))
pick(6, pages=[long_q["page"]], slug="siman-long-question", type_he="פתיחת סימן עם שאלה ארוכה",
     why=f"סימן {long_q['letter']}: תיבת השאלה הארוכה ביותר בספר, {metrics[long_q['page']]['question_box_lines']} שורות")
short = min((s for s in simanim if s["end_page"] == s["page"] and s["answer_lines"] >= 2), key=lambda s: (s["answer_lines"], s["page"]))
pick(7, pages=[short["page"]], slug="siman-short-answer", type_he="סימן עם תשובה קצרה",
     why=f"סימן {short['letter']}: התשובה הקצרה ביותר שמסתיימת בעמוד פתיחתה, {short['answer_lines']} שורות עד קישוט הסיום")
long_a = max(simanim, key=lambda s: (s["pages"], -s["page"]))
mid = [q for q in range(long_a["page"] + 1, long_a["end_page"]) if q not in [h[0] for h in heads]]
cont = mid[len(mid) // 2] if mid else long_a["page"] + 1
pick(8, pages=[long_a["page"], cont], slug="siman-long-answer", type_he="סימן עם תשובה ארוכה",
     why=f"סימן {long_a['letter']}: התשובה הארוכה ביותר, {long_a['pages']} עמודים (עמוד {long_a['page']} עד {long_a['end_page']}); מוצגים עמוד הפתיחה ועמוד המשך ({cont})")
sub = sorted(body_pages, key=lambda p: (-int(metrics[p]["subheads"]), p))
pick(9, pages=sub[:1], slug="subheads", type_he="עמוד עם כותרות משנה",
     why=f"העמוד עם מספר כותרות המשנה הגדול ביותר ({metrics[sub[0]]['subheads']} כותרות 12.96pt)")
bp = sorted((p for p in body_pages if p != sub[0]), key=lambda p: (-(small_parens(metrics[p]) + int(metrics[p]["bold_lead_lines"])), p))
pick(10, pages=bp[:1], slug="bold-and-parens", type_he="עמוד עם פסקאות מודגשות וסוגריים",
     why=f"הניקוד הגבוה ביותר לסוגריים קטנות ({small_parens(metrics[bp[0]])} תווים בגודל 10.16bp) ולמילים פותחות מודגשות ({metrics[bp[0]]['bold_lead_lines']} שורות), מחוץ לעמוד שנבחר לכותרות המשנה")
pick(11, pages=[], slug="footnotes", type_he="עמוד עם הערות שוליים רבות",
     why="לא קיים בספר הישן: אין אף הערת שוליים בכל 251 העמודים (ראו הערות האיכות)")
sn = sorted(body_pages, key=lambda p: (-int(metrics[p]["margin_lines"]), p))
pick(12, pages=sn[:1], slug="side-notes", type_he="עמוד עם הערות שול",
     why=f"העמוד עם מספר שורות הערות השול הגדול ביותר ({metrics[sn[0]]['margin_lines']} שורות 7.5pt)")
lead = sorted((p for p in body_pages if p not in (sub[0], bp[0])), key=lambda p: (-int(metrics[p]["bold_lead_lines"]), p))
pick(13, pages=lead[:1], slug="opening-words", type_he="אות פתיחה (drop cap)",
     why=f"אין אות פתיחה מוגדלת בספר הישן; המקבילה היא מילת הפתיחה המודגשת של הפסקה. מוצג העמוד עם הכי הרבה פסקאות כאלה ({metrics[lead[0]]['bold_lead_lines']}), מחוץ לעמודים שכבר נבחרו")
single = [p for p in body_pages if int(metrics[p]["left_lines"]) == 0 and int(metrics[p]["right_lines"]) > 0]
pick(14, pages=[toc_pages[1]], slug="single-column", type_he="עמוד חד-טורי",
     why=f"אין אף עמוד חד-טורי בגוף הספר (0 מתוך {len(body_pages)}); העמודים החד-טוריים היחידים הם עמודי תוכן העניינים {toc_pages[0]}–{toc_pages[-1]}")
pick(15, pages=[toc_pages[0], toc_pages[-1]], slug="toc", type_he="עמודי תוכן העניינים",
     why=f"עמוד התוכן הראשון והאחרון ({toc_pages[0]} ו-{toc_pages[-1]}) מתוך {len(toc_pages)}")
pick(16, pages=[index_pages[0], index_pages[len(index_pages) // 2]], slug="index", type_he="עמודי מפתח",
     why=f"עמוד המפתח הראשון ועמוד מאמצע המפתח מתוך {len(index_pages)}")
pair = [p for p in body_pages if p % 2 == 0 and p + 1 in body_pages and "ornament" not in metrics[p]["features"]
        and "ornament" not in metrics[p + 1]["features"] and metrics[p]["header_halacha"] == metrics[p + 1]["header_halacha"]
        and sn[0] not in (p, p + 1)]
pr = pair[len(pair) // 2]
pick(17, pages=[pr, pr + 1], slug="even-odd-headers", type_he="עמודים זוגיים ואי-זוגיים עם כותרות עליונות ומספרי עמוד",
     why=f"צמד עמודים עוקבים ({pr} זוגי, {pr + 1} אי-זוגי) של המשך תשובה בלי כותרות, כדי לראות את היפוך סדר הכותרת ואת שיקוף השוליים")
endp = [p for p in body_pages if any(e["kind"] == "ornament" and float(e["baseline_y"]) > max(
    [float(s["baseline"]) for s in segs[p] if s["zone"] in ("right", "left")] or [0]) for e in elements.get(p, []))]
endp.sort(key=lambda p: (-(max(float(e["baseline_y"]) for e in elements[p] if e["kind"] == "ornament")), p))
pe = endp[0]
pick(18, pages=[pe], slug="ornament-end", type_he="עמוד המסיים סימן עם קישוט סיום",
     why=f"קישוט הסיום הוא האלמנט האחרון בעמוד, אחרי שני הטורים ({len(endp)} עמודים כאלה; נבחר זה שבו הקישוט הנמוך ביותר)")
pick(19, pages=[max(metrics)], slug="last-page", type_he="העמוד האחרון של הספר",
     why=f"עמוד {max(metrics)} מתוך {len(metrics)}; סוף המפתח")


def dense_score(p):
    r = metrics[p]
    return int(r["gershayim_like"]) + int(r["geresh_like"]) + int(r["hyphen_chars"]) + small_parens(r) + int(r["niqqud_chars"])


dense = sorted(body_pages, key=lambda p: (-dense_score(p), p))
pick(20, pages=dense[:1], slug="dense-punctuation", type_he="דוגמה עם גרשיים, גרש, מקפים, סוגריים ופיסוק צפוף",
     why=f"הסכום הגבוה ביותר של גרשיים, גרש, מקפים וסוגריים קטנים בעמוד ({dense_score(dense[0])}); בספר אין כלל ניקוד")
lowest = sorted(body_pages, key=lambda p: (-float(metrics[p]["lowest_glyph_bottom"]), p))
pick(21, pages=lowest[:1], slug="extreme-column-bottom", type_he="נוסף: הטור הנמוך ביותר בספר",
     why=f"העמוד שבו תחתית הגליפים של הטור האחרון היא הנמוכה ביותר ({metrics[lowest[0]]['lowest_glyph_bottom']}bp), לקביעת הגבול התחתון המדוד")
widest = sorted(body_pages, key=lambda p: (-float(metrics[p]["gap_max_pt"]), p))
pick(22, pages=widest[:1], slug="widest-word-gap", type_he="נוסף: מרווח המילים הרחב ביותר בספר",
     why=f"העמוד עם מרווח המילים הרחב ביותר ({metrics[widest[0]]['gap_max_pt']}bp), לקביעת הגבול העליון המדוד")

# ------------------------------------------------------------------ rendering
doc = fitz.open(PDF)


def render(p, path, dpi=DPI, clip=None):
    pix = doc[p - 1].get_pixmap(dpi=dpi, clip=fitz.Rect(*clip) if clip else None, colorspace=fitz.csRGB)
    pix.save(path, jpg_quality=85)
    return os.path.getsize(path)


def page_metrics_text(p):
    r = metrics[p]
    parts = []
    if r["kind"] == "body":
        parts.append(f"טור ימין {r['right_lines']} שורות, x {r['right_x0']}–{r['right_x1']}, בסיס ראשון {r['right_top']}, אחרון {r['right_bottom']}")
        parts.append(f"טור שמאל {r['left_lines']} שורות, x {r['left_x0']}–{r['left_x1']}, בסיס ראשון {r['left_top']}, אחרון {r['left_bottom']}")
        if r["imbalance_pt"] != "":
            parts.append(f"הפרש תחתית הטורים {r['imbalance_pt']}bp = {r['imbalance_lines']} שורות")
        parts.append(f"מרווח בין בסיסים חציון {r['right_pitch']}bp")
        if r["gaps"]:
            parts.append(f"מרווחי מילים ({r['gaps']}): חציון {r['gap_median_pt']}, p90 {r['gap_p90_pt']}, p99 {r['gap_p99_pt']}, מקסימום {r['gap_max_pt']}bp, מעל 1em {r['gap_over_1em_pct']}%")
        parts.append(f"שורות ברוחב מלא (כותרות ושאלות) {r['full_lines']}, שורות בשוליים {r['margin_lines']}")
    parts.append(f"גדלים (bp:תווים) {r['size_hist']}")
    parts.append(f"ציורים {r['drawing_kinds'] or 'אין'}")
    if r["header_text"]:
        parts.append(f"כותרת עליונה: {r['header_text']}; קו הכותרת y={r['header_rule_y']}, x {r['header_rule_x0']}–{r['header_rule_x1']}")
    return "; ".join(parts)


B = summary["body"]
E = summary["text_edges"]
odd, even = E["odd"], E["even"]


def g(k):
    return B.get(k)


def one(qbox_pages=None):
    return qbox_pages


def notes(i, pages):
    p = pages[0] if pages else None
    r = metrics[p] if p else None
    N = {
        1: lambda: "נכון: השער הוא תיבה ממוסגרת פעמיים (מסגרת חיצונית 1.8pt בשחור 85%, פנימית 0.5pt בשחור 55%, ריפוד 16pt) שבמרכזה, מלמעלה למטה: קו–מעוין–קו; 'שאלות ותשובות' 15pt; שם הספר 36pt בגופן מודגש אמיתי; כותרת משנה 15pt; קישוט שלושה מעוינים; 'בעזר החונן לאדם דעת' 13pt; שם המחבר 16pt מודגש; קו–מעוין–קו. אין כותרת עליונה ואין מספר עמוד. "
           "חובה שלא יקרה במנוע החדש: לא להוסיף כותרת עליונה או מספר לשער; לא להדפיס את שם הספר בגופן רגיל מוגדל (בספר RED ה'מודגש' הוא הגופן הרגיל בגודל גדול); לא לשנות את סדר הרכיבים.",
        2: lambda: "נכון: עמוד ריק לגמרי (אין טקסט, אין קווים, אין כותרת) מיד אחרי השער, והעמוד שאחריו נושא את המספר 'ג' — כלומר העמוד הריק נספר. "
           "חובה שלא יקרה: לא להשמיט את העמוד הריק ולא להדפיס בו כותרת עליונה או מספר.",
        3: lambda: f"נכון: כותרת החלק מודפסת בגודל 18.93bp (19pt) מודגשת וממורכזת ברוחב הטקסט, במרחק 0.8cm מראש בלוק הטקסט; 0.5cm מתחתיה מופיעה מיד כותרת ההלכה הראשונה (17.43bp) ומתחתיה סימן א, בלי עמוד נפרד לכותרת החלק. הכותרת העליונה בעמוד זה מציגה את שם ההלכה. "
           f"בעמוד זה: בסיס כותרת החלק {next((e['baseline_y'] for e in elements.get(p, []) if e['kind'] == 'part_title'), '?')}bp, בסיס כותרת ההלכה {next((e['baseline_y'] for e in elements.get(p, []) if e['kind'] == 'halacha_title'), '?')}bp, והטורים מתחילים בבסיס {r['right_top']}bp. "
           "חובה שלא יקרה: לא להפריד בין כותרת החלק לכותרת ההלכה הראשונה בעמוד חדש; לא להדפיס את כותרת החלק בגודל אחר.",
        4: lambda: "נכון: כותרת הלכה ממורכזת ומודגשת בגודל 17.43bp (17.5pt), אחרי רווח של 0.5em; המנוע הישן משאיר לפחות 9 שורות מתחת לה (needspace), ולכן היא אף פעם לא נשארת בודדת בתחתית העמוד; מעמוד זה ואילך מופיע שם ההלכה בכותרת העליונה. "
           f"בעמוד זה: בסיס כותרת ההלכה {next((e['baseline_y'] for e in elements.get(p, []) if e['kind'] == 'halacha_title'), '?')}bp, והכותרת העליונה: {r['header_text']}. "
           "חובה שלא יקרה: לא להציב כותרת הלכה בתחתית עמוד או טור; לא לעדכן את הכותרת העליונה עמוד אחד מוקדם או מאוחר.",
        5: lambda: f"נכון: כותרת הסימן תופסת את רוחב הטקסט כולו ואינה נמצאת בתוך טור: קו ברוחב 1.5cm, מעוין, 'סימן' ומספרו בגימטריה בגודל 13.95bp מודגש, מעוין, קו. מתחת, ברווח 0.65em, השאלה בתיבה אפורה (6% שחור, ריפוד 8pt, רוחב 0.82 מרוחב הטקסט) בגודל 11.96bp מודגש; מתחת לתיבה, ברווח 1.2em, מתחילים שני הטורים. "
           f"בעמוד זה: {r['features']}; בסיס הכותרת {next((e['baseline_y'] for e in elements.get(p, []) if e['kind'] == 'siman_heading'), '?')}bp; {r['right_lines']} שורות בטור הימני ו-{r['left_lines']} בשמאלי. "
           f"חובה שלא יקרה: לא להציב את השאלה בתוך טור; לא להשאיר כותרת סימן בלי שורות תשובה מתחתיה (המנוע הישן שומר מקום לכותרת ול-6 שורות לפחות); מרווח בין מילים עד {g('gap_p99_pt')}bp ב-99% מהמקרים (הספר RED עובר 1em ברוב המרווחים — ראו דוח שלב 3).",
        6: lambda: f"נכון: שאלה ארוכה נשברת לשורות בתוך התיבה האפורה, ביישור מלא, בגודל 11.96bp מודגש ובמרווח שורות 16.8pt. "
           f"בעמוד זה: {r['question_box_lines']} שורות שאלה; התיבה {next((e['text'] for e in elements.get(p, []) if e['kind'] == 'question_box'), '')}; הטורים מתחילים בבסיס {r['right_top']}bp. "
           "חובה שלא יקרה: לא למתוח את שורות השאלה במרווחים גדולים בין מילים (בעמוד 40 של ספר RED שורות השאלה מפוזרות); לא לחתוך את השאלה בין עמודים.",
        7: lambda: f"נכון: גם תשובה קצרה מודפסת בשני טורים שמתחילים מתחת לתיבת השאלה, ומיד אחריה קישוט הסיום; אין מילוי מלאכותי של העמוד. "
           f"בעמוד זה: {short['answer_lines']} שורות תשובה עד הקישוט; הפרש תחתית הטורים {r['imbalance_pt']}bp. "
           "חובה שלא יקרה: לא לפתוח עמוד חדש לתשובה קצרה (בספר RED 3.05 עמודים לסימן לעומת 1.82 בספר הישן); לא למתוח את שורות הטורים כדי לאזן אותם.",
        8: lambda: f"נכון: תשובה ארוכה זורמת מהטור הימני לשמאלי ומעמוד לעמוד ברצף; בעמודי ההמשך שני הטורים מלאים מהבסיס הראשון ({g('right_top')}bp) ועד סמוך לתחתית בלוק הטקסט, בלי לחזור על כותרת הסימן. "
           f"בעמוד ההמשך {cont}: {metrics[cont]['right_lines']} שורות בטור הימני (עד {metrics[cont]['right_bottom']}bp) ו-{metrics[cont]['left_lines']} בשמאלי (עד {metrics[cont]['left_bottom']}bp), הפרש של {metrics[cont]['imbalance_pt']}bp; מרווחי מילים: חציון {metrics[cont]['gap_median_pt']}, p99 {metrics[cont]['gap_p99_pt']}, מקסימום {metrics[cont]['gap_max_pt']}bp. "
           "חובה שלא יקרה: לא לאזן טורים באמצע תשובה על ידי מתיחת מרווחים; לא להשאיר טור אחד קצר בעמוד המשך (בעמוד 40 של ספר RED הטור השמאלי קצר בהרבה מהימני).",
        9: lambda: f"נכון: כותרת משנה ממורכזת בתוך הטור, מודגשת, בגודל 12.91bp (12.96pt), עם רווח של 0.85em לפניה ו-0.25em אחריה, והיא אינה נשארת בתחתית טור (nopagebreak). "
           f"בעמוד זה {r['subheads']} כותרות משנה: " + "; ".join(f"{e['text']} (בסיס {e['baseline_y']}bp)" for e in elements.get(p, []) if e["kind"] == "subhead") + ". "
           "חובה שלא יקרה: לא להציב כותרת משנה כשורה רגילה בתחילת פסקה או בסוף טור; לא להדפיס אותה בגודל הגוף.",
        10: lambda: f"נכון: פסקאות נפתחות במילה או שתיים מודגשות בגודל 13.87bp (13.92pt) בגופן מודגש אמיתי, ואחריהן רווח קבוע של 0.48em (חציון מדוד {g('lead_gap_median_pt')}bp בכל הספר); אזכורי מקורות מודפסים בסוגריים קטנים בגודל 10.16bp (10.2pt). "
            f"בעמוד זה: {r['bold_lead_lines']} שורות המתחילות במילה מודגשת, {small_parens(r)} תווים בגודל הקטן (10.16bp) ו-{r['paren_chars']} תווי סוגריים בסך הכל. "
            "חובה שלא יקרה: לא להדפיס את מילת הפתיחה בגופן הרגיל בגודל 13.9bp בלבש (כך עושה ספר RED); לא להדפיס סוגריים בגודל הגוף.",
        11: lambda: f"לא קיים בספר הישן. הראיות: בקובץ המקור book.tex אין אף שימוש ב-\\footnote או ב-\\torahfn בגוף המסמך; בכל 251 העמודים לא נמצא קו הערת שוליים (קו ברוחב 0.35 מרוחב הטקסט) ולא נמצא טקסט בגודל 9bp או פחות בתוך הטורים. "
            "ההגדרה קיימת בקדם-המסמך אך מעולם לא הופעלה: הערה בגודל 8.5pt עם סימון בגימטריה מודגש ונקודה, וקו ברוחב 0.35 מרוחב הטקסט ובעובי 0.45pt. "
            "משמעות למנוע החדש: אין דגם ישן להשוואה; אם מופיעות הערות שוליים, יש להסתמך על הגדרת הקדם-מסמך ולתעד זאת כהחלטה חדשה, לא כשחזור.",
        12: lambda: f"נכון: הערות השול הן ציוני קטעים בגודל 7.47bp (7.5pt), מודגשים, בשחור 78%, בתיבה ברוחב 1.6cm שמחוץ לבלוק הטקסט, במרחק 0.28cm ממנו, והן צמודות לשורה שבה מתחיל הפסקה. "
            f"בעמוד זה {r['margin_lines']} שורות הערות שול; דוגמאות: " + "; ".join(f"{s['text'].strip()} (x {fnum(s['x0'])}–{fnum(s['x1'])}, בסיס {fnum(s['baseline'])})" for s in [x for x in segs.get(p, []) if x["zone"].startswith("margin")][:4]) + ". "
            "חובה שלא יקרה: לא להדפיס את הערת השול בתוך הטור או בגודל הגוף; לא להדביק אותה לשורה אחרת; לא להסתיר אותה כשהיא ארוכה (היא נשברת לשורות של 9pt).",
        13: lambda: f"אין אות פתיחה מוגדלת (drop cap) בספר הישן: הגודל הגדול ביותר בתוך הטורים בכל הספר הוא 13.87bp, גודלן של מילות הפתיחה המודגשות. "
            f"בעמוד זה {r['bold_lead_lines']} פסקאות הנפתחות במילה מודגשת; השתיים הראשונות מופיעות בשורות הראשונות של הטור הימני. "
            "חובה שלא יקרה: אם המנוע החדש מציג אות פתיחה, זה שינוי עיצוב שאין לו אח ואח בספר הישן והוא טעון אישור מפורש.",
        14: lambda: f"נכון: כל עמודי הגוף בספר הישן הם דו-טוריים ({len(body_pages)} עמודי גוף, 0 חד-טוריים). העמודים החד-טוריים היחידים הם עמודי תוכן העניינים, שבהם כל שורה פרוסה על רוחב הטקסט כולו ({odd['L']}–{odd['R']}bp בעמוד אי-זוגי). "
            "חובה שלא יקרה: לא להדפיס תשובה של סימן בטור אחד; לא להדפיס את תוכן העניינים בשני טורים.",
        15: lambda: "נכון: תוכן העניינים נפתח בכותרת 17.93bp (18pt) מודגשת וממורכזת; כותרת החלק 13.43bp מודגשת וממורכזת; שורת הלכה בגודל 11.46bp מודגשת, נקודות מובילות ומספר עמוד מודגש בגימטריה; שורת סימן מוזזת פנימה ב-1em, האות והנקודה מודגשות, נושא הסימן בגודל 11.96bp, נקודות מובילות ומספר עמוד. הכותרת העליונה בעמודים אלה היא 'תוכן העניינים'. "
            "חובה שלא יקרה: לא לוותר על תוכן העניינים; לא להדפיס מספרי עמוד שאינם תואמים למקום הסימן בפועל (המנוע הישן משתמש בהפניות פנימיות); לא להדפיס את הרשומות בטורים.",
        16: lambda: "נכון: המפתח נפתח בכותרת 18.93bp מודגשת ובכותרת משנה 11.46bp ('לפי סדר האלף-בית'), וממשיך בשני טורים בגודל 9.47bp (9.5pt) ובמרווח שורות 13.2pt; אות הכותרת 12.95bp מודגשת וממורכזת בטור; נושא בקו מודגש; רשומה מוזזת ב-0.7em, נקודות מובילות, מספר עמוד מודגש בגימטריה ואחריו '(עמ' ' עם מספר העמוד של הסימן. "
            "חובה שלא יקרה: לא להשמיט את המפתח; לא להדפיס את רשומות המפתח בגודל הגוף; לא לתת מספרי עמוד שגויים.",
        17: lambda: f"נכון: בעמוד אי-זוגי שם הספר בימין הכותרת, אחריו המעוין ושם ההלכה, קו ממורכז, ומספר העמוד בגימטריה בקצה השמאלי; בעמוד זוגי הסדר הפוך: המספר בימין ושם הספר בשמאל. שם הספר והמספר בגודל 11.46bp מודגש, שם ההלכה בגודל 10.46bp, המעוין 6.97bp, הקו בעובי 0.95pt בגובה y=55.69bp. השוליים משתקפים: השול הפנימי 2.6cm ({odd['R']}–{fnum(515.905 - odd['R'])} בעמוד אי-זוגי מימין; {even['L']} בעמוד זוגי משמאל) והחיצוני 2.4cm. "
            f"בעמוד {pr} (זוגי): {metrics[pr]['header_text']}; בעמוד {pr + 1} (אי-זוגי): {metrics[pr + 1]['header_text']}. "
            "חובה שלא יקרה: לא להדפיס את הכותרת באותו סדר בשני סוגי העמודים; לא להשתמש במספר רגיל במקום גימטריה; לא לומר בכותרת הלכה שאינה הלכת העמוד.",
        18: lambda: f"נכון: סוף כל סימן מסומן בקישוט ממורכז ברוחב הטקסט: קו ברוחב 1.2cm (עובי 0.45pt, שחור 65%), שלושה מעוינים (2.6pt אפור, 4.6pt שחור, 2.6pt אפור) וקו; הקישוט בא 0.55em אחרי הטורים ו-0.7em לפני המשך. "
            f"בעמוד זה בסיס הקישוט {next((e['baseline_y'] for e in elements.get(p, []) if e['kind'] == 'ornament'), '?')}bp, אחרי הטורים שמסתיימים ב-{r['right_bottom']} ו-{r['left_bottom']}bp. "
            "חובה שלא יקרה: לא להשמיט את קישוט הסיום; לא להדפיס אותו בתוך טור; לא להציב אותו בראש עמוד חדש בנפרד מהטקסט שהוא סוגר.",
        19: lambda: f"נכון: הספר מסתיים במפתח, בלי דף קולופון; בעמוד האחרון יש {r['right_lines']} שורות בטור הימני ו-{r['left_lines']} בשמאלי, והכותרת העליונה היא {r['header_text']}. "
            "חובה שלא יקרה: לא להוסיף עמוד סיכום או הודעת סיום; לא להשאיר עמוד ריק בסוף.",
        20: lambda: f"נכון: גרשיים וגרש מודפסים כסימני ציטוט עבריים (” ו-’) שמודבקים לאות, מקף עברי מודפס מתו המקף הרגיל (232 מקפים בספר), סוגריים של אזכורים קטנים מגוף הטקסט. בעמוד זה: {r['gershayim_like']} גרשיים, {r['geresh_like']} גרש, {r['hyphen_chars']} מקפים, {r['paren_chars']} סוגריים. "
            "בספר הישן אין כלל ניקוד (0 תווי ניקוד בכל 251 העמודים), ולכן אין דגם ישן לניקוד. "
            "חובה שלא יקרה: לא להחליף מקף במינוס או בקו מפריד בין מילים; לא להדפיס גרשיים כשני גרשים בנפרד; לא להפריד סימן פיסוק מהמילה שלפניו במרווח.",
        21: lambda: f"גבול תחתון מדוד: בעמוד זה תחתית הגליפים של השורה האחרונה היא {r['lowest_glyph_bottom']}bp, כלומר נותרו {r['bottom_whitespace']}bp עד תחתית הדף; בכל הספר המרחק הקטן ביותר הוא {g('bottom_whitespace_min')}bp. שימו לב: זה נמוך מן התחתית הנומרית של בלוק הטקסט (660.47bp), מפני שמנגנון הטורים מציב את השורה האחרונה כך שרק עומק השורה חורג. "
            "חובה שלא יקרה: לא להניח שהשורה האחרונה יכולה לרדת מתחת ל-665.4bp; כל עמוד במנוע החדש צריך להיבדק במדד זה.",
        22: lambda: f"גבול עליון מדוד למרווח בין מילים: בעמוד זה המרווח הרחב ביותר בין שתי מילים הוא {r['gap_max_pt']}bp (הגדול בספר); חציון המרווחים בספר {g('gap_median_pt')}bp, 99% מהמרווחים עד {g('gap_p99_pt')}bp, ואין אף מרווח מעל 1em (12bp) בספר. "
            "חובה שלא יקרה: לא לקבל עמוד שבו יותר מ-1% מהמרווחים עוברים 1em; בספר RED החציון הוא 14.17bp ו-71% מהמרווחים עוברים 1em (מדידה באותו כלי).",
    }
    return N[i]()


rows = []
seen = {}
for i in sorted(sel):
    s = sel[i]
    files = []
    for p in s["pages"]:
        tag = f"p{p:03d}-{s['slug']}"
        rp = os.path.join(OUT, "renders", tag + ".jpg")
        render(p, rp)
        tp = os.path.join(OUT, "text", tag + ".txt")
        with open(tp, "w", encoding="utf-8") as f:
            f.write("\n".join(reading.get(p, [f"=== page {p} (no text)"])) + "\n")
        lp = os.path.join(OUT, "lines", tag + "-lines.csv")
        rows_p = segs.get(p, [])
        with open(lp, "w", newline="", encoding="utf-8-sig") as f:
            fields = list(rows_p[0].keys()) if rows_p else ["page", "zone", "seq", "x0", "y0", "x1", "y1", "baseline", "width", "size", "sizes",
                                                            "font", "fonts", "flags", "rtl", "text"]
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows_p)
        files.append((p, os.path.relpath(rp, OUT), os.path.relpath(tp, OUT), os.path.relpath(lp, OUT)))
    feats = " | ".join(f"עמוד {p}: {metrics[p]['features']}" for p in s["pages"])
    rows.append({
        "id": i, "page_type": s["type_he"], "pdf_pages": " ".join(str(p) for p in s["pages"]), "exists": "yes" if s["pages"] else "no",
        "why_chosen": s["why"], "special_features": feats,
        "render_files": " ".join(f[1] for f in files), "text_files": " ".join(f[2] for f in files),
        "lines_files": " ".join(f[3] for f in files),
        "key_metrics": " | ".join(f"עמוד {p}: {page_metrics_text(p)}" for p in s["pages"]),
        "quality_notes": notes(i, s["pages"]),
    })
    for p in s["pages"]:
        seen.setdefault(p, []).append(i)

with open(os.path.join(OUT, "atlas-index.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

# contact sheets (low resolution) for a quick visual check of the whole atlas
pages_unique = sorted(seen)
per = 4
sheet_list = []
for n in range(0, len(pages_unique), per):
    group = pages_unique[n:n + per]
    tiles = []
    for p in group:
        pix = doc[p - 1].get_pixmap(dpi=100, colorspace=fitz.csRGB)
        im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        tiles.append((p, im))
    tw, th = tiles[0][1].size
    sheet = Image.new("RGB", (2 * tw + 12, 2 * th + 36), (90, 90, 90))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(sheet)
    for k, (p, im) in enumerate(tiles):
        x = 4 + (k % 2) * (tw + 4)
        y = 20 + (k // 2) * (th + 12)
        dr.text((x + 2, y - 14), f"page {p}", fill=(255, 255, 255))
        sheet.paste(im, (x, y))
    name = f"sheets/sheet-{len(sheet_list) + 1}.jpg"
    sheet.save(os.path.join(OUT, name), quality=72)
    sheet_list.append({"file": name, "pages": group})

json.dump({"label": LABEL, "pdf": PDF, "dpi": DPI, "samples": rows, "sheets": sheet_list,
           "simanim": simanim, "pages_used": seen}, open(os.path.join(OUT, "atlas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in rows:
    print(r["id"], r["pdf_pages"] or "-", r["page_type"], "|", r["why_chosen"])
print("sheets:", [(s["file"], s["pages"]) for s in sheet_list])
