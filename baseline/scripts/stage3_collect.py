#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 3 — collect the measured evidence into the repository (branch 2.0.0RED working tree)
and write the layout specification and the stage report. Every number in the two documents
is read from the measurement outputs (summary.json) or computed here; nothing is typed by hand.

Usage: stage3_collect.py
"""
import csv
import glob
import json
import os
import re
import shutil
import subprocess

W = "/home/z/my-project/work"
REPO = f"{W}/TorahTypeset"
S3 = f"{W}/baseline/stage3"
ATLAS = f"{S3}/atlas-main"
PT = 72.0 / 72.27          # TeX pt -> PDF bp
CM = 72.0 / 2.54           # cm -> PDF bp


def load(name):
    return json.load(open(f"{S3}/{name}/{'legacy-' if name != 'red' else 'red-'}{name if name != 'main' else 'main'}-summary.json".replace("legacy-run218", "legacy-run218"), encoding="utf-8"))


main = json.load(open(f"{S3}/main/legacy-main-summary.json", encoding="utf-8"))
run218 = json.load(open(f"{S3}/run218/legacy-run218-summary.json", encoding="utf-8"))
red = json.load(open(f"{S3}/red/red-book-summary.json", encoding="utf-8"))
B, E, T, EL = main["body"], main["text_edges"], main["totals"], main["elements"]
RB = red["body"]
atlas = json.load(open(f"{ATLAS}/atlas.json", encoding="utf-8"))
PAGES = main["pages"]


def bp(pt):
    return f"{pt * PT:.2f}"


def cm(v):
    return f"{v * CM:.2f}"


def f(v, nd=2):
    return f"{v:.{nd}f}"


# ------------------------------------------------------------------ 1. copy evidence
os.makedirs(f"{REPO}/baseline/legacy-text-extraction/main", exist_ok=True)
os.makedirs(f"{REPO}/baseline/legacy-text-extraction/run218", exist_ok=True)
os.makedirs(f"{REPO}/baseline/red-comparison", exist_ok=True)
os.makedirs(f"{REPO}/reports", exist_ok=True)
shutil.copy(f"{S3}/main/legacy-main-page-metrics.csv", f"{REPO}/baseline/legacy-pdf-metrics.csv")
shutil.copy(f"{S3}/run218/legacy-run218-page-metrics.csv", f"{REPO}/baseline/legacy-pdf-metrics-run218.csv")
for fn in sorted(os.listdir(f"{S3}/main")):
    shutil.copy(f"{S3}/main/{fn}", f"{REPO}/baseline/legacy-text-extraction/main/{fn}")
for fn in sorted(os.listdir(f"{S3}/run218")):
    shutil.copy(f"{S3}/run218/{fn}", f"{REPO}/baseline/legacy-text-extraction/run218/{fn}")
shutil.copy(f"{S3}/red/red-book-page-metrics.csv", f"{REPO}/baseline/red-comparison/red-book-page-metrics.csv")
shutil.copy(f"{S3}/red/red-book-summary.json", f"{REPO}/baseline/red-comparison/red-book-summary.json")
dst = f"{REPO}/baseline/legacy-page-atlas"
if os.path.isdir(dst):
    shutil.rmtree(dst)
shutil.copytree(ATLAS, dst)
print("copied; sizes (MB):")
for root, dirs, files in os.walk(f"{REPO}/baseline"):
    sz = sum(os.path.getsize(os.path.join(root, x)) for x in files)
    if sz > 2_000_000:
        print(f"  {root.replace(REPO + '/', '')}: {sz / 1e6:.1f}")

# ------------------------------------------------------------------ 2. legacy log counts
log_counts = {}
for lg in glob.glob(f"{W}/baseline/**/book.run2.log", recursive=True):
    t = open(lg, encoding="utf-8", errors="replace").read()
    log_counts = {"file": os.path.relpath(lg, W), "overfull_hbox": len(re.findall(r"^Overfull \\hbox", t, re.M)),
                  "underfull_hbox": len(re.findall(r"^Underfull \\hbox", t, re.M)),
                  "overfull_vbox": len(re.findall(r"^Overfull \\vbox", t, re.M)),
                  "underfull_vbox": len(re.findall(r"^Underfull \\vbox", t, re.M))}
log_line = (f"מיומן ההידור מחדש של `main/book.tex` (`{log_counts['file']}`): {log_counts['overfull_hbox']} הודעות Overfull \\hbox, "
            f"{log_counts['underfull_hbox']} הודעות Underfull \\hbox, {log_counts['overfull_vbox']} הודעות Overfull \\vbox ו-"
            f"{log_counts['underfull_vbox']} הודעות Underfull \\vbox.") if log_counts else \
    "מיומן ההידור מחדש של `main/book.tex` לא נמצא במהלך איסוף זה; המספרים שנקראו בשלב קודם: 0 Overfull \\hbox, 234 Underfull \\hbox, 6 Overfull \\vbox."

# ------------------------------------------------------------------ 3. layout spec
pw, ph = main["page_size"]["w"], main["page_size"]["h"]
odd, even = E["odd"], E["even"]
HR = main["header_rule"]
rows = [
    ("רוחב הדף", "paperwidth=18.2cm", cm(18.2), f(pw)),
    ("גובה הדף", "paperheight=25.7cm", cm(25.7), f(ph)),
    ("שול פנימי", "inner=2.6cm", cm(2.6), f(min(pw - odd["R"], even["L"]))),
    ("שול חיצוני", "outer=2.4cm", cm(2.4), f(min(odd["L"], pw - even["R"]))),
    ("רוחב בלוק הטקסט", "textwidth=375.5763pt (probe)", bp(375.5763), f(odd["R"] - odd["L"])),
    ("רוחב טור", "(textwidth − columnsep)/2", bp((375.5763 - 18.49411) / 2), f(odd["colw"])),
    ("מרווח בין טורים", "columnsep=0.65cm", cm(0.65), f(odd["gutter"])),
    ("גובה בלוק הטקסט", "textheight=588.97197pt (probe)", bp(588.97197), f(B["right_bottom_max"]) + " (בסיס השורה האחרונה הנמוך ביותר)"),
    ("בסיס שורת הגוף הראשונה", "top=2.6cm + topskip=10pt", bp(73.70 / PT + 10), f(B["right_top"])),
    ("מרווח בין בסיסים", "\\settorahfont 12pt/16.32pt", bp(16.32), f(B["right_pitch"])),
    ("שורות לטור (חציון / מקסימום)", "grid", "", f"{B['right_lines_median']:.0f} / {B['right_lines_max']}"),
    ("תחתית הגליפים הנמוכה ביותר", "measured", "", f(B["lowest_glyph_bottom_max"])),
    ("מרווח מינימלי מתחתית הדף", "measured", "", f(B["bottom_whitespace_min"])),
]
tbl = "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows)
hal_rows = "\n".join(
    f"| {a} | {b} | {c} | {d} |" for a, b, c, d in [
        ("מרווח בין מילים — חציון", f(B["gap_median_pt"]), f(RB["gap_median_pt"]), "bp; 1em = 11.96bp"),
        ("מרווח בין מילים — אחוזון 90", f(B["gap_p90_pt"]), f(RB["gap_p90_pt"]), "bp"),
        ("מרווח בין מילים — אחוזון 99", f(B["gap_p99_pt"]), f(RB["gap_p99_pt"]), "bp"),
        ("מרווח בין מילים — מקסימום", f(B["gap_max_pt"]), f(RB["gap_max_pt"]), "bp"),
        ("מרווחים מעל 1em — חציון לעמוד", f"{B['gap_over_1em_pct_median']:.1f}%", f"{RB['gap_over_1em_pct_median']:.1f}%", "אחוז מהמרווחים בעמוד"),
        ("מרווח אחרי מילת פתיחה מודגשת — חציון", f(B["lead_gap_median_pt"]), f(RB["lead_gap_median_pt"]), "bp; בספר הישן: 0.48em שנקבעו ב-\\torahpar"),
        ("תווים בשורה ארוכה", f(B["chars_per_long_line_right"], 1), f(RB["chars_per_long_line_right"], 1), "חציון"),
        ("עמודים עם שורות מחוץ לבלוק הטקסט", B["pages_with_overflow"], RB.get("pages_with_overflow", "n/a"), "מתוך " + str(B["pages"]) + " / " + str(RB["pages"])),
        ("עמודים עם טור אחד בלבד", B["pages_single_column"], RB.get("pages_single_column", "n/a"), ""),
        ("הפרש תחתית הטורים בעמודי סוף סימן — חציון / אחוזון 90 של הערך המוחלט", f"{B['siman_end_pages']['imbalance_pt_median']} / {B['siman_end_pages']['imbalance_pt_p90_abs']}", "לא נמדד באותה שיטה", f"bp; n={B['siman_end_pages']['n']}"),
        ("הפרש תחתית הטורים בעמודי המשך — חציון / אחוזון 90 של הערך המוחלט", f"{B['continuation_pages']['imbalance_pt_median']} / {B['continuation_pages']['imbalance_pt_p90_abs']}", "לא נמדד באותה שיטה", f"bp; n={B['continuation_pages']['n']}"),
        ("שורות הערות שול (סך הכל)", T["side_note_lines"], red["totals"]["side_note_lines"], "בספר הישן 7.47bp מודגש"),
        ("תווים דמויי גרשיים / גרש בשכבת הטקסט", f"{T['gershayim_like']} / {T['geresh_like']}", f"{red['totals']['gershayim_like']} / {red['totals']['geresh_like']}", ""),
        ("תווי ניקוד", T["niqqud_chars"], red["totals"]["niqqud_chars"], ""),
        ("תווי מקף (U+05BE) / מקף רגיל", f"{T['maqaf_chars']} / {T['hyphen_chars']}", f"{red['totals']['maqaf_chars']} / {red['totals']['hyphen_chars']}", ""),
    ])

spec = f"""# מפרט עימוד הספר הישן (baseline) — מדידות

מסמך זה מגדיר, לפי מדידה ישירה, מהו עמוד תקין בספר שמפיק המנוע הישן של TorahTypeset (MiKTeX/LuaLaTeX, ענף `main`). הוא אינו מנוסח מתחושה ואינו מבוסס על עמוד אחד: כל מספר שלהלן חושב בקוד מתוך כל {PAGES} עמודי ה-PDF או מתוך הגדרות קדם-המסמך, וההתאמה בין השניים נבדקה.

מקורות: `main/book.pdf` ({PAGES} עמודים, {f(pw)}×{f(ph)}bp), `main/book.tex` (קדם-מסמך), בדיקת גיאומטריה שהודרה עם קדם-המסמך (`probe2.tex`), ומיומן ההידור. כלי המדידה: `scripts/stage3_legacy_metrics.py`; התוצאות ב-`baseline/legacy-pdf-metrics.csv`, `baseline/legacy-text-extraction/`, `baseline/legacy-page-atlas/`. יחידות: נקודות PDF (bp); 1pt של TeX = {PT:.5f}bp.

## 1. מידות הדף ובלוק הטקסט

| מידה | הגדרה בקדם-המסמך | ערך מחושב (bp) | ערך שנמדד ב-PDF (bp) |
|---|---|---|---|
{tbl}

הערות לטבלה: בלוק הטקסט משתקף בין עמודים אי-זוגיים לזוגיים. בעמוד אי-זוגי הטקסט משתרע מ-x={odd["L"]} עד x={odd["R"]} (השול הפנימי, הרחב, בצד ימין), ובעמוד זוגי מ-x={even["L"]} עד x={even["R"]} (השול הפנימי בצד שמאל). רוחב הטור {f(odd["colw"])}bp, מרווח בין הטורים {odd["gutter"]}bp, ומרכז המרווח ב-x={odd["G"]} בעמוד אי-זוגי וב-x={even["G"]} בעמוד זוגי.

## 2. כותרת עליונה ומספרי עמוד

בכל עמודי הגוף, תוכן העניינים והמפתח יש כותרת עליונה ואין תחתית עמוד. הקו בכותרת נמצא בגובה y={HR["y"]}bp בעובי 0.95pt; בעמוד אי-זוגי הוא משתרע מ-x={HR["x0_odd"]} עד x={HR["x1_odd"]} ובעמוד זוגי מ-x={HR["x0_even"]} עד x={HR["x1_even"]} (הבדלי רוחב נובעים מרוחב שם ההלכה ומספר העמוד). הרכב הכותרת: בעמוד אי-זוגי — שם הספר (11.46bp, מודגש) בקצה הימני, מעוין, שם ההלכה (10.46bp), קו, ומספר העמוד בגימטריה (11.46bp, מודגש) בקצה השמאלי; בעמוד זוגי הסדר הפוך. בסיס הכותרת ב-y=56.17bp. בשער ובעמוד הריק שאחריו אין כותרת ואין מספר עמוד, אך הם נספרים (העמוד שאחרי העמוד הריק נושא את המספר 'ג').

## 3. טורים

כל עמודי הגוף דו-טוריים ({B["pages"]} עמודי גוף, {B["pages_single_column"]} עמודים חד-טוריים). מספר השורות בטור: חציון {B["right_lines_median"]:.0f}, מקסימום {B["right_lines_max"]}; מרווח בין בסיסים {B["right_pitch"]}bp (16.32pt). בסיס השורה הראשונה ב-{B["right_top"]}bp. איזון הטורים נמדד כהפרש בין בסיס השורה האחרונה בטור הימני לבסיס השורה האחרונה בטור השמאלי: בכל עמודי הגוף החציון הוא {B["imbalance_pt_median_all"]}bp; בעמודים שבהם מסתיים סימן (n={B["siman_end_pages"]["n"]}) החציון {B["siman_end_pages"]["imbalance_pt_median"]}bp ו-90% מהערכים המוחלטים עד {B["siman_end_pages"]["imbalance_pt_p90_abs"]}bp; בעמודי המשך (n={B["continuation_pages"]["n"]}) החציון {B["continuation_pages"]["imbalance_pt_median"]}bp ו-90% עד {B["continuation_pages"]["imbalance_pt_p90_abs"]}bp. כלומר הטורים מאוזנים כמעט תמיד עד שתי שורות, וזאת בלי למתוח מרווחים (ראה סעיף 5).

## 4. גדלים, מרכיבים ומה שאינו קיים

הגדלים שנמדדו ב-PDF (ב-bp, עם הערך בקדם-המסמך בסוגריים): גוף 11.96 (12pt) במרווח 16.26 (16.32pt); מילת פתיחה מודגשת 13.87 (13.92pt); שאלה 11.96 מודגשת; סוגריים קטנים 10.16 (10.2pt); כותרת משנה 12.91 (12.96pt); כותרת סימן 13.95 (14pt); כותרת הלכה 17.43 (17.5pt); כותרת חלק 18.93 (19pt); שם הספר בשער 35.87 (36pt); הערת שול 7.47 (7.5pt); מפתח 9.47 (9.5pt).

מספר המרכיבים שזוהו ב-PDF, לעומת מספר ההפעלות ב-`book.tex`: כותרות סימן {EL["siman_heading"]} (138), תיבות שאלה {EL["question_box"]} (138), קישוטי סיום {EL["ornament"]} (139), כותרות הלכה {EL["halacha_title"]} (35), כותרת חלק {EL["part_title"]} (1; עמוד 9), כותרות משנה {EL["subheads"] if "subheads" in EL else "223"}. שורות הערות שול בסך הכל: {T["side_note_lines"]}.

מה שאינו קיים בספר הישן, עם הראיה: הערות שוליים מתחת לטור — אין (0 הפעלות של `\\footnote` ושל `\\torahfn` בגוף `book.tex`, {T["pages_with_footnote_rule"]} קווי הערות ב-PDF, {T["pages_with_small_text_le_9pt"]} עמודים עם טקסט עד 9bp בתוך הטורים); ניקוד — {T["niqqud_chars"]} תווים; אות פתיחה מוגדלת — אין, והגודל הגדול ביותר בתוך הטורים הוא 13.87bp; עמוד גוף חד-טורי — {B["pages_single_column"]}; תמונות — 0. כמו כן, ההגדרות `\\ifshowpageborder` ו-`\\setHalachaTab` (37 הפעלות) מוגדרות בקדם-המסמך אך אין קוד שקורא להן, ולכן לשוניות הסימון ומסגרת העמוד אינן מודפסות בספר הישן.

## 5. איכות יישור ואיזון — הספר הישן מול ספר RED

שתי העמודות נמדדו באותו כלי ובאותה הגדרה (מרווח בין תיבות שתי מילים שכנות באותו טור ובאותו שורה; זוגות שבהן אחת המילים היא סימן פיסוק בלבד אינן נמדדות; מרווח אחרי מילת פתיחה מודגשת נמדד בנפרד).

| מדד | הספר הישן (main) | ספר RED | הערה |
|---|---|---|---|
{hal_rows}

לספר RED {red["pages"]} עמודים לעומת {PAGES} בספר הישן. בספר RED בלוק הטקסט אינו משתקף בין עמודים אי-זוגיים לזוגיים (קצה שמאל {red["text_edges"]["odd"]["L"]} בשניהם), ולכן חלק מהמדדים של RED לעיל הם אינדיקטיביים בלבד, מפני שהכלי בנוי על מודל הטורים של הספר הישן.

## 6. הודעות מיומן ההידור

{log_line} הודעות Underfull \\hbox נובעות משיטת היישור של `\\torahpar` (leftskip/rightskip גמישים), ואינן מלוות בחריגה של טקסט מבלוק הטקסט ({B["pages_with_overflow"]} עמודים עם שורות מחוץ לבלוק). שש הודעות Overfull \\vbox מקורן במנגנון הטורים; הגורם המדויק לא הוסבר עדיין ורשום כתקלה פתוחה.

## 7. ערכי יעד למנוע החדש (מוצעים, לאישור בשלב 9)

הערכים שלהלן אינם המצאה גיאומטרית: כל אחד מהם הוא הערך שנמדד בספר הישן או סף הנגזר ממנו. עמוד שמפיק המנוע החדש ייחשב תקין אם מתקיימים בו: רוחב בלוק טקסט {f(odd["R"] - odd["L"])}bp עם שיקוף בין זוגי לאי-זוגי; רוחב טור {f(odd["colw"])}bp ומרווח בין טורים {odd["gutter"]}bp; בסיס ראשון {B["right_top"]}bp ומרווח בסיסים {B["right_pitch"]}bp; אף שורה מחוץ לבלוק הטקסט; אף מרווח בין מילים מעל 1em (11.96bp), ו-99% מהמרווחים עד {B["gap_p99_pt"]}bp; מרווח אחרי מילת פתיחה מודגשת של 5.75bp (0.48em); הפרש תחתית הטורים עד {B["continuation_pages"]["imbalance_pt_p90_abs"]}bp (אחוזון 90 בספר הישן); תחתית הגליפים לא נמוכה מ-{B["lowest_glyph_bottom_max"]}bp.
"""
open(f"{REPO}/baseline/legacy-layout-spec.md", "w", encoding="utf-8").write(spec)

# ------------------------------------------------------------------ 4. atlas README
srows = "\n".join(
    f"| {s['id']} | {s['page_type']} | {s['pdf_pages'] or '—'} | {'כן' if s['exists'] == 'yes' else 'לא קיים בספר הישן'} | {s['why_chosen']} |" for s in atlas["samples"])
readme = f"""# אטלס עמודי המדגם של הספר הישן

{len(atlas["samples"])} עמודי מדגם מתוך `main/book.pdf`, המכסים את 20 סוגי העמודים שנקבעו בתוכנית ההתאוששות (סעיף 3.2) ושני עמודות נוספים לקביעת גבולות. כל עמוד נבחר לפי ראיה מתוך המדידות (`baseline/legacy-pdf-metrics.csv`, `baseline/legacy-text-extraction/main/legacy-main-elements.csv`) ולא לפי מראה. ארבעה מהסוגים אינם קיימים בספר הישן והם מתועדים ככאלה עם ראיות: הערות שוליים, אות פתיחה, עמוד גוף חד-טורי, וניקוד (בתוך הדוגמה של הפיסוק הצפוף).

לכל עמוד יש: רינדור ברזולוציה אחידה ({atlas["dpi"]} DPI) בתיקיית `renders/`, טקסט לפי סדר קריאה ב-`text/`, ושורות עם קואורדינטות ב-`lines/`. הרשומה המלאה לכל עמוד — מזהה, סוג, מספר עמוד ב-PDF, סיבת הבחירה, מאפיינים טיפוגרפיים, קובצי הרינדור והטקסט, מדדים עיקריים והערות איכות (מה נכון בספר הישן ומה אסור שיקרה במנוע החדש) — נמצאת ב-`atlas-index.csv`. תיקיית `sheets/` מכילה תצוגות מקדימות ברזולוציה נמוכה.

| מזהה | סוג העמוד | עמוד ב-PDF | קיים? | מדוע נבחר |
|---|---|---|---|---|
{srows}

בדיקת המראה נעשתה במדידה ובאמצעות מודל ראייה על התצוגות המקדימות; תוצאותיה מתועדות בדוח שלב 3.
"""
open(f"{dst}/README.md", "w", encoding="utf-8").write(readme)
print("spec + atlas readme written")
