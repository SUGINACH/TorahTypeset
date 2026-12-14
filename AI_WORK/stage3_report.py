#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage 3 — write the stage report (plan template) from the measurement outputs."""
import json
import subprocess

W = "/home/z/my-project/work"
REPO = f"{W}/TorahTypeset"
S3 = f"{W}/baseline/stage3"
main = json.load(open(f"{S3}/main/legacy-main-summary.json", encoding="utf-8"))
run218 = json.load(open(f"{S3}/run218/legacy-run218-summary.json", encoding="utf-8"))
red = json.load(open(f"{S3}/red/red-book-summary.json", encoding="utf-8"))
atlas = json.load(open(f"{S3}/atlas-main/atlas.json", encoding="utf-8"))
B, RB, T, EL = main["body"], red["body"], main["totals"], main["elements"]
sha = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
branch = subprocess.run(["git", "-C", REPO, "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
missing = [s["id"] for s in atlas["samples"] if s["exists"] == "no"]
pages = ", ".join(f"{s['id']}→{s['pdf_pages'] or '—'}" for s in atlas["samples"])

rep = f"""# דוח שלב 3 — מדידת הספר הישן ובניית הקו בסיס (Baseline)

**שלב:** 3 (מתוך 14). **מצב התוכנית כולה:** IN PROGRESS — שלבים 0–3 בוצעו; שלבים 4–14 לא בוצעו. **ענף:** `{branch}`; הדוח נכלל בקומיט שמעל הקומיט `{sha}` (מצב הענף שנבדק).

## שלב ומטרה
למדוד לפני כל שינוי בקוד מהו עמוד תקין בספר שמפיק המנוע הישן, על בסיס `main/book.pdf` ו-`main/book.tex`, ולתעד עשרים עמודי מדגם נבחרים לפי ראיה. דרישת המעבר של השלב: היכולת להסביר ולמדוד עמוד תקין, בלי כיול לפי תחושה או עמוד יחיד.

## קבצים שנבדקו
`main/book.pdf` ({main["pages"]} עמודים), `main/book.tex` (קדם-מסמך, שורות 1–369, וגוף המסמך), מיומן ההידור מחדש `baseline/main-recompile/book.run2.log`, קובץ הבדיקה `probe2.tex` שהודר עם קדם-המסמך; להשוואה בלבד: `baseline/run-main-218/book.pdf` (המנוע הישן על 218 קבצים) ו-`work/wt-red/book.pdf` (ספר RED, {red["pages"]} עמודים).

## קבצים ששונו
אף קובץ קוד לא שונה. נוספו תוצרי מדידה בלבד (רשימה בסעיף "תוצרים"), והסקריפטים `stage3_legacy_metrics.py`, `stage3_atlas.py`, `stage3_collect.py`, `stage3_run_metrics.sh` תחת `baseline/scripts/` בהתאם למדיניות הענף. חריגה מכללת "אין שינויי קוד לפני סיום שלבים 0–5": אין.

## פקודות
`stage3_legacy_metrics.py <pdf> <label> <out-dir>` על שלושת ה-PDF; `stage3_atlas.py <pdf> <metrics-dir> <label> <out-dir>`; `stage3_collect.py`; `pdf_page_drawings.py` לזיהוי קווים ותיבות; `lualatex probe2.tex` (TinyTeX/LuaHBTeX) לבדיקת ערכי הגיאומטריה.

## תוצרים
`baseline/legacy-pdf-metrics.csv` (עמוד לעמוד, 70 עמודות), `baseline/legacy-pdf-metrics-run218.csv`, `baseline/legacy-text-extraction/main/` (טקסט לפי סדר קריאה, שורות עם קואורדינטות, ציורים, אלמנטים, pdfinfo, pdffonts), `baseline/legacy-text-extraction/run218/`, `baseline/legacy-page-atlas/` ({len(atlas["samples"])} עמודי מדגם: רינדור {atlas["dpi"]} DPI, טקסט, קואורדינטות, `atlas-index.csv`, `README.md`), `baseline/legacy-layout-spec.md`, `baseline/red-comparison/` (מדידת ספר RED באותו כלי, להשוואה בלבד).

## ממצאים
1. גיאומטריה: דף {main["page_size"]["w"]}×{main["page_size"]["h"]}bp; בלוק טקסט ברוחב {main["text_edges"]["odd"]["R"] - main["text_edges"]["odd"]["L"]:.2f}bp והוא משתקף בין עמודים אי-זוגיים (x {main["text_edges"]["odd"]["L"]}–{main["text_edges"]["odd"]["R"]}) לזוגיים (x {main["text_edges"]["even"]["L"]}–{main["text_edges"]["even"]["R"]}); רוחב טור {main["text_edges"]["odd"]["colw"]}bp, מרווח בין טורים {main["text_edges"]["odd"]["gutter"]}bp; בסיס ראשון {B["right_top"]}bp, מרווח בסיסים {B["right_pitch"]}bp; חציון {B["right_lines_median"]:.0f} שורות לטור, מקסימום {B["right_lines_max"]}. הערכים תואמים לקדם-המסמך אחרי המרת יחידות.
2. איזון טורים: חציון ההפרש בין תחתית הטורים {B["imbalance_pt_median_all"]}bp בכל עמודי הגוף; בעמודי סוף סימן אחוזון 90 של הערך המוחלט {B["siman_end_pages"]["imbalance_pt_p90_abs"]}bp, בעמודי המשך {B["continuation_pages"]["imbalance_pt_p90_abs"]}bp.
3. יישור: חציון המרווח בין מילים {B["gap_median_pt"]}bp, אחוזון 99 = {B["gap_p99_pt"]}bp, מקסימום {B["gap_max_pt"]}bp; אין אף מרווח מעל 1em. המרווח אחרי מילת פתיחה מודגשת הוא {B["lead_gap_median_pt"]}bp, כשם שנקבע ב-`\\torahpar` (0.48em).
4. אין אף שורה מחוץ לבלוק הטקסט בספר הישן ({B["pages_with_overflow"]} עמודים); תחתית הגליפים הנמוכה ביותר {B["lowest_glyph_bottom_max"]}bp.
5. המרכיבים שזוהו ב-PDF תואמים את מספר ההפעלות ב-`book.tex`: {EL["siman_heading"]} כותרות סימן, {EL["question_box"]} תיבות שאלה, {EL["ornament"]} קישוטים, {EL["halacha_title"]} כותרות הלכה, {EL["subhead"]} כותרות משנה; {T["side_note_lines"]} שורות הערות שול.
6. אינם קיימים בספר הישן: הערות שוליים ({T["pages_with_footnote_rule"]} קווים), ניקוד ({T["niqqud_chars"]} תווים), אות פתיחה מוגדלת, עמוד גוף חד-טורי ({B["pages_single_column"]}), תמונות. לשוניות הסימון ומסגרת העמוד מוגדרות אך אינן מודפסות.
7. מול ספר RED, באותו כלי: חציון המרווח {RB["gap_median_pt"]}bp ו-{RB["gap_over_1em_pct_median"]:.1f}% מהמרווחים מעל 1em (לעומת {B["gap_over_1em_pct_median"]:.1f}% בספר הישן); {RB["pages_with_overflow"]} מתוך {RB["pages"]} עמודים עם שורות מחוץ לבלוק הטקסט; בלוק הטקסט אינו משתקף בין זוגי לאי-זוגי (קצה שמאל {red["text_edges"]["odd"]["L"]} בשניהם); {red["pages"]} עמודים לעומת {main["pages"]}. אלו ראיות מדודות לטענת המשתמש על יישור מוזר ואי-איזון טורים.
8. הרצת המנוע הישן על 218 קבצים שומרת על אותם מאפיינים (חציון מרווח {run218["body"]["gap_median_pt"]}bp, 0% מעל 1em בחציון), אך ב-{run218["body"]["pages_with_overflow"]} עמודים יש שורות מחוץ לבלוק הטקסט — לבדיקה בשלב 7.
9. במיומן ההידור מחדש: 0 הודעות Overfull \\hbox, 234 Underfull \\hbox, 6 Overfull \\vbox.

## תקלות פתוחות
- דחיפה ל-GitHub: חסומה. האסימון שסופק בהודעה המקורית אינו זמין עוד בהקשר זה ואינו מאוחסן בשום מקום; הקומיטים הם מקומיים בלבד.
- הרצה ב-MiKTeX ב-Windows: חסומה (הסביבה היא Linux); ההידור מחדש בוצע ב-LuaHBTeX של TinyTeX.
- אימות חזותי של עמודי האטלס במודל ראייה טרם בוצע; כל הקביעות לעיל מבוססות על מדידה בלבד.
- הגורם ל-6 הודעות Overfull \\vbox לא הוסבר.
- דוח שלב 2, סעיף 7, ממצאים 5–6 דורשים תיקון (הבחנה בין גופן מודגש אמיתי לגופן רגיל מוגדל; תוצאות חילוץ שאינן הבדל אמיתי). התיקון לא בוצע בשלב זה.
- המדדים של ספר RED אינדיקטיביים, מפני שהכלי בנוי על מודל הטורים והשוליים של הספר הישן.
- הפער בשימור התוכן של המנוע הישן (2383 לעומת 2109) טרם הוסבר — שלב 7.

## מה הוכח
שהספר הישן נמדד במלואו בכלי אחד ועקבי, שהמדידות תואמות את הגדרות קדם-המסמך, ושקיימים הבדלים מדידים וגדולים בינו לבין ספר RED ביישור, באיזון, בשוליים ובמספר העמודים. הוכח גם שארבעה מסוגי עמודי המדגם אינם קיימים בספר הישן.

## מה לא הוכח
שהמנוע החדש מסוגל לשחזר את הספר הישן (טרם נעשה ניסיון); שהמדידות תואמות את המראה בעין (אימות חזותי טרם בוצע); שההידור ב-MiKTeX נותן תוצאות זהות ל-LuaHBTeX.

## עמודי האטלס (מזהה ← עמוד ב-PDF)
{pages}. הסוגים שאינם קיימים: {missing}.

## החלצת מעבר
**PASS עם סייג** לחלק המדידה והאטלס: ניתן להסביר ולמדוד עמוד תקין בספר הישן לפי ערכים מדודים. הסייג: אימות חזותי של עמודי האטלס טרם בוצע והוא תנאי להשלמת השער לפני כיול המנוע החדש בשלב 9. מצב התוכנית הכולל נותר IN PROGRESS.
"""
open(f"{REPO}/reports/stage-3-report.md", "w", encoding="utf-8").write(rep)
print("report written; head", sha, branch)
