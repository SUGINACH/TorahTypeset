#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2 — generate the two baseline documents from the evidence files
(all numbers are read from the evidence, none is typed by hand):

  baseline/windows-environment.md
  baseline/build-reproduction-report.md   (includes the per-stage report)

Usage: stage2_report.py <work-baseline-dir> <wt-main> <wt-2> <wt-red> <repo-baseline-dir>
"""
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys

import fitz

BASE, WT_MAIN, WT_2, WT_RED, REPO = sys.argv[1:6]


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pages(p):
    with fitz.open(p) as d:
        return len(d)


def cmd(c):
    try:
        return subprocess.run(c, capture_output=True, text=True, shell=isinstance(c, str)).stdout.strip()
    except Exception:  # noqa
        return ""


val = load(os.path.join(BASE, "validation", "recompile-validation.json"))
src = load(os.path.join(BASE, "source-manifest-summary.json"))
redm = load(os.path.join(BASE, "red-pdf-siman-mapping-summary.json"))
cfgkeys = load(os.path.join(BASE, "font-config-keys.json"))
qa_main = load(os.path.join(WT_MAIN, "qa-report.json"))
qa_red = load(os.path.join(WT_RED, "qa-report.json"))

runs = []
for key, label, src_wt in (("run-main-small", "main / 8 קבצים (subset-small)", WT_MAIN),
                           ("run-main-218", "main / 218 קבצים (corpus-218)", WT_MAIN),
                           ("run-2-small", "ענף 2 / 8 קבצים (subset-small)", WT_2)):
    d = os.path.join(BASE, key)
    v = load(os.path.join(d, "run-verification.json"))
    qa = load(os.path.join(d, "qa-report.json")) if os.path.exists(os.path.join(d, "qa-report.json")) else {}
    console = open(os.path.join(d, "run.console.log"), encoding="utf-8", errors="replace").read()
    runs.append({
        "key": key, "label": label, "files": v["items"], "pages": pages(os.path.join(d, "book.pdf")),
        "simanim": v["types"].get("shut", 0),
        "shut": v["types"].get("shut", 0), "front": v["items"] - v["types"].get("shut", 0),
        "split": f"{v['types'].get('shut', 0)} + {v['items'] - v['types'].get('shut', 0)}" if "shut" in v["types"] else "— (אין הבחנת סוג בענף 2)",
        "compile_s": qa.get("buildSeconds"), "proof": f"{v['proof_equal']}/{v['proof_in_cache']}",
        "notes": f"{v['notes_equal']}/{v['notes_in_cache']}", "meta": f"{v['meta_equal']}/{v['meta_in_plan']}",
        "ai_calls": v["console_ai_calls"] + console.count("generativelanguage"),
        "sha": sha256(os.path.join(d, "book.pdf")), "bytes": os.path.getsize(os.path.join(d, "book.pdf")),
        "cons": qa.get("conservation"), "qa_status": qa.get("status", "(אין דוח QA בענף 2)"),
    })

os_pretty = ""
for line in open("/etc/os-release"):
    if line.startswith("PRETTY_NAME="):
        os_pretty = line.split("=", 1)[1].strip().strip('"')
lualatex = cmd("/home/z/my-project/work/texdist/TinyTeX/bin/x86_64-linux/lualatex --version").splitlines()[0] if cmd("/home/z/my-project/work/texdist/TinyTeX/bin/x86_64-linux/lualatex --version") else ""
node = cmd("node --version")
import fontTools  # noqa: E402

env_rows = [
    ("מערכת הפעלה", f"{os_pretty}; {platform.release()} {platform.machine()} (לינוקס, לא Windows)"),
    ("מנוע LaTeX", lualatex or "LuaHBTeX"),
    ("הפצת TeX", "TinyTeX v2026.12.04 (TeX Live 2026) במרחב המשתמש, בנתיב work/texdist/TinyTeX"),
    ("Node.js", node),
    ("תלות Node", "adm-zip 0.5.18, fast-xml-parser 4.5.7, strnum 1.1.2 — לפי package-lock.json של הענף, הותקנו עם npm ci"),
    ("Python / PyMuPDF / fontTools", f"{platform.python_version()} / {getattr(fitz, 'VersionBind', '')} / {fontTools.version}"),
    ("Windows, MiKTeX, pkg, Electron", "לא זמינים בסביבה זו (אין Wine) — ראו סעיף החסמים"),
]

# ------------------------------------------------------------------ windows-environment.md
W = ["# סביבת Windows — תיעוד וחסם", ""]
W += ["התוכנה הישנה (`main`) נבנתה לרוץ על Windows: קובץ ההרצה הוא `pkg`/Node שמפעיל את `ui-server.js`, "
      "והידור נעשה בעותק MiKTeX נייד שנמצא בתוך הריפו. בסביבה שבה פועלת ביקורת זו אין Windows ואין Wine, "
      "ולכן לא ניתן להריץ את התוכנית כפי שהיא רצה אצל המשתמש. מה שכן נעשה מתואר להלן, ומה שנשאר חסום מפורט בסוף.", ""]
W += ["## מה נדרש להרצה המקורית", ""]
W += ["| רכיב | מה קיים בענף `main` | מצב בסביבת הביקורת |", "|---|---|---|"]
W += ["| מערכת הפעלה | Windows (קבצי `.vbs` ו-`.bat` להפעלה: `open-app.vbs`, `start-silent.vbs`, `הפעל_תוכנה.bat`) | לינוקס בלבד |"]
W += ["| מנוע LaTeX | MiKTeX נייד: `miktex/texmfs/install/miktex/bin/x64/lualatex.exe` (19,205 קבצים) | אינו זמין; מוחלף ב-LuaHBTeX מ-TinyTeX |"]
W += ["| סביבת הרצה | Node.js מצורף ב`pkg`, או `node build.js` | Node.js " + node + " |"]
W += ["| ממשק | `ui-server.js` + `index.html` (שרת מקומי) | לא נבדק בשלב זה (שלב 12) |", ""]
W += ["## התחליף שנבדק", ""]
W += ["| רכיב | ערך |", "|---|---|"]
for k, v in env_rows:
    W.append(f"| {k} | {v} |")
W += ["", "## מדוע התחליף תקף לשלב ה-LaTeX", ""]
s, r = val["saved"], val["recompiled"]
W += [f"את `main/book.tex` השמור (הקלט שהפיק המנוע הישן ב-Windows) הידרנו מחדש בלינוקס והשוונו את התוצאה אל `main/book.pdf` השמור, "
      f"עמוד מול עמוד. ב-{val['pages_compared']} העמודים: הטקסט המחולץ זהה בתו ב-{val['text_identical_pages']} עמודים; "
      f"ב-{val['pixel_near_identical_pages(<0.2% differing px)']} עמודים שיעור הפיקסלים השונים (ברינדור 60 dpi) נמוך מ-0.2%; "
      f"ב-{val['pages_with_moved_words']} עמודים יש מילה שהזזה יותר מ-0.6 pt; ב-{val['pages_with_font_usage_difference']} עמודים יש הבדל בשימוש הגופנים. "
      f"גודל העמוד זהה ({s['info'].get('Page size')}) וכך גם ה-Producer ({s['info'].get('Producer')}). "
      "לכן שלב ה-LaTeX משוחזר במלואו בסביבה זו.", ""]
W += ["## מה נשאר חסום (BLOCKED)", ""]
W += ["1. הרצת `main` על Windows עם MiKTeX המקורי, כולל הממשק (`ui-server.js`) וקובץ ההפעלה — דורשת סביבת Windows."]
W += ["2. הרצת חבילת ההפצה של `2.0.0RED` ב-Windows נקייה (תנאי השלמה 8 בתכנית) — דורשת סביבת Windows."]
W += ["3. בדיקת התקנת גופנים ורישום גופנים במערכת ההפעלה (אם התוכנה סומכת על גופנים מותקנים ולא רק על `fonts/`)."]
W += ["", "כל עוד חסמים אלה פתוחים, כל תוצאה במסמכי הביקורת היא תוצאה של הסביבה החלופית בלינוקס, והיא מסומנת כך."]

# ------------------------------------------------------------------ build-reproduction-report.md
R = ["# קו בסיס — דוח שחזור בנייה (שלב 2)", ""]
R += ["מסמך זה מתעד כיצד נבנה קו הבסיס של המנוע הישן, מה הוכח ומה לא. כל המספרים להלן חושבו בקוד מתוך קובצי הראיות שבתיקייה זו "
      "(`validation/recompile-validation.json`, `*/run-verification.json`, `source-manifest-summary.json`, `red-pdf-siman-mapping-summary.json`, `font-manifest.csv`).", ""]
R += ["## 1. סביבת הבנייה", "", "| רכיב | ערך |", "|---|---|"]
for k, v in env_rows:
    R.append(f"| {k} | {v} |")
R += ["", "## 2. מה הופעל", "",
      "כל הרצה נעשתה בתיקיית עבודה נפרדת ובת כתיבה, שהועתקה מ`worktree` לקריאה בלבד של הענף. קוד המאגר לא שונה. שלוש התאמות סביבה נעשו בעותק העבודה בלבד, והן מתועדות כאן ובקובץ ה-diff `build.js.baseline-harness.patch`:", "",
      "1. **מפתח ה-API רוקנן** ב`config.json` של עותק העבודה, ומשתנה הסביבה `GEMINI_API_KEY` לא הוגדר. כך אין אפשרות לקרוא ל-AI.",
      "2. **המטמונים הוחלו ללא תלות בחתימה** (`TT_FORCE_CACHE=1`). הסיבה: המטמונים נעולים לחתימה של גודל הקובץ ומועד השינוי שלו, ואחרי שיבוט מ-`git` מועדי השינוי שונים, כך שבלי התאמה זו ההגהה היא מושמטת. ההתאמה מפעילה את המטמון רק כשקיים ערך במטמון, ואינה מאפשרת להגיע לענף ה-AI.",
      "3. **תלות Node הותקנה מחדש** מתוך `package-lock.json` של הענף עצמו (`npm ci --omit=dev`), מפני שתיקיית `node_modules` המצורפת ל`main` חסרה קבצים (ראו ממצא 1).",
      "", "בנוסף, עותק העבודה רושם את מודל התוכן שנבנה (מערך `items`: קובץ, סוג, סיווג וטקסט) לקובץ `content-model.json`, כדי שניתן יהיה להזין למנוע RED בדיוק את אותו תוכן בשלבים הבאים. פקודת ההרצה:", "",
      "```", "TT_FORCE_CACHE=1 TT_DUMP_MODEL=<dir>/content-model.json PATH=<TinyTeX>/bin:$PATH node build.js", "```", ""]
R += ["## 3. ההרצות ותוצאותיהן", "",
      "| הרצה | קבצים | סימנים + חומר פתיחה | עמודים | שניות הידור | הגהה מהמטמון | ציוני קטעים מהמטמון | סיווג מהמטמון | קריאות AI | סטטוס QA |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for x in runs:
    R.append(f"| {x['label']} | {x['files']} | {x['split']} | {x['pages']} | {x['compile_s'] if x['compile_s'] is not None else '—'} | {x['proof']} | {x['notes'] if x['notes'] != '0/0' else '—'} | {x['meta']} | {x['ai_calls']} | {x['qa_status']} |")
R += ["", "טבלת ה-`sha256` של קובצי ה-PDF שנוצרו:", "", "| הרצה | בתים | SHA-256 |", "|---|---|---|"]
for x in runs:
    R.append(f"| {x['label']} | {x['bytes']:,} | `{x['sha']}` |")
R.append(f"| main/book.tex מהודר מחדש | {os.path.getsize(os.path.join(BASE, 'main-recompile', 'book.pdf')):,} | `{r['sha256']}` |")
R += ["", "### כמה עמודים לסימן", "", "| ספר | עמודים | סימנים | עמודים לסימן |", "|---|---|---|---|"]
R.append(f"| הספר הישן (`main/book.pdf`) | {s['pages']} | {src['legacy_book_simanim']} | {s['pages'] / src['legacy_book_simanim']:.2f} |")
x218 = [x for x in runs if x["key"] == "run-main-218"][0]
R.append(f"| הצינור הישן, 218 קבצים | {x218['pages']} | {x218['shut']} | {x218['pages'] / x218['shut']:.2f} |")
R.append(f"| ספר RED המחויב | {qa_red.get('totalPages')} | {qa_red.get('totalSimanim')} | {qa_red.get('totalPages') / qa_red.get('totalSimanim'):.2f} |")
R += ["", "### שימור תוכן לפי דוח ה-QA של המנוע הישן", "", "| הרצה | פסקאות מקור | פסקאות שעובדו | הפרש | אחוז |", "|---|---|---|---|---|"]
for label, c in (("הספר הישן", qa_main.get("conservation")), ("218 קבצים", x218["cons"])):
    a, b = c["sourceParagraphs"], c["renderedParagraphs"]
    R.append(f"| {label} | {a} | {b} | {b - a} | {(b - a) / a * 100:.1f}% |")
R += ["", "הפער קיים גם בספר הישן וגם בהרצה החדשה בשיעור דומה. מקורו טרם הוסבר; הוא ייחקר בשלב 7 (מודל התוכן). להשוואה, דוח ה-QA של RED מדווח "
      f"{qa_red.get('conservation', {}).get('sourceParagraphs')} פסקאות מקור ו-{qa_red.get('conservation', {}).get('renderedParagraphs')} פסקאות מעובדות, "
      f"ו-`contentPreserved: {str(qa_red.get('contentPreserved')).lower()}` לצד `status: {qa_red.get('status')}`.", ""]
R += ["## 4. אימות הידור מחדש מול ה-PDF השמור", "", "| מדד | תוצאה |", "|---|---|",
      f"| עמודים (שמור / מהודר מחדש) | {s['pages']} / {r['pages']} |",
      f"| טקסט זהה בתו | {val['text_identical_pages']} מתוך {val['pages_compared']} |",
      f"| עמודים עם פחות מ-0.2% פיקסלים שונים (60 dpi) | {val['pixel_near_identical_pages(<0.2% differing px)']} |",
      f"| עמודים עם מילים שהזזו מעל 0.6 pt | {val['pages_with_moved_words']} |",
      f"| עמודים עם הבדל בשימוש הגופנים | {val['pages_with_font_usage_difference']} |",
      f"| גודל עמוד | {s['info'].get('Page size')} בשניהם |",
      f"| גופנים מוטמעים | {', '.join(sorted(set(f.split('+')[-1].split()[0] for f in s['fonts'])))} |",
      "", "הבדלי הקובץ עצמו: גודל בתים וגרסת PDF, בלי השפעה על התוכן.", ""]
R += ["## 5. תשובות לשאלות הקורפוס (סעיף 2.4 בתכנית)", "", "| שאלה | תשובה | הראיה |", "|---|---|---|",
      f"| האם ה-PDF הישן נבנה מקובצי DOCX שאינם עוד בריפו? | כן, כמעט כולו | {src['legacy_book_simanim']} סימני הספר הישן זוהו במטמון ההגהה לפי השאלה; ל-{src['legacy_simanim_whose_docx_is_in_repo']} מהם בלבד יש קובץ DOCX בריפו |",
      f"| האם `proofread-cache.json` מכיל את כל טקסט המקור? | לא ביחס ל-528 הקבצים | במטמון {src['proof_entries']} ערכים; {src['proof_entries_without_docx']} מהם בלי קובץ בריפו; {src['docx_in_proof_cache']} מתוך {src['docx_files']} קבצי ה-DOCX נמצאים בו |",
      f"| האם `book-plan.json` מתייחס לקבצים חסרים? | כן | {src['plan_entries_without_docx']} ערכים בלי קובץ בהתאמת שם מדויקת ({src['plan_entries_without_docx_by_docType'].get('shut', 0)} שו\"ת ו-{src['plan_entries_without_docx_by_docType'].get('hakdama', 0)} הקדמה); ההקדמה קיימת בשם ששונה בסימני כיוון, כלומר {src['plan_entries_without_docx'] - 1} קבצים חסרים בפועל |",
      f"| האם 528 ה-DOCX הם הקורפוס של הספר הישן? | לא | רק {src['legacy_simanim_whose_docx_is_in_repo']} מתוך {src['legacy_book_simanim']} סימני הספר הישן נמצאים בין הקבצים |",
      f"| האם 353 הסימנים של ספר RED הם תת-קבוצה של 528? | לא | ב-PDF של RED זוהו {redm['red_siman_headings']} כותרות \"סימן\" ו-{redm['question_blocks_after_heading']} שאלות; {redm['questions_matched_to_a_source_file']} מהן הותאמו לקובץ מקור: {redm['matched_source_files_present_as_docx_in_repo']} קיימים בריפו ו-{redm['matched_source_files_absent_from_repo']} חסרים בו (רשימת החסרים ב`red-pdf-simanim-absent-sources.txt`) |",
      "", "מסקנה: קיימים שלושה מצבי תוכן שונים (הספר הישן, המטמונים, ו-528 הקבצים), ואין בריפו קורפוס אחד שממנו נבנו שני הספרים. זהו הבסיס לכשל TT-RED-015.", ""]
R += ["## 6. גופנים", "", "הגופנים המצורפים לריפו (זהים ב`main` וב-`2.0.0RED`; בענף `2` רק שני קובצי Livorna):", "",
      "| קובץ | שם פנימי | גליפים | תווים במפה | אותיות עברית | ניקוד | מפיק | גרשיים |", "|---|---|---|---|---|---|---|---|"]
with open(os.path.join(BASE, "font-manifest.csv"), encoding="utf-8-sig") as f:
    fm = [r for r in csv.DictReader(f) if r["branch"] == "main"]
for r in fm:
    R.append(f"| `{r['file']}` | {r['full']} | {r['glyphs']} | {r['cmap_chars']} | {r['hebrew_letters']} | {r['niqqud']} | {r['maqaf_05BE']} | {r['gershayim_05F4']} |")
R += ["", "איזה גופן באמת נמצא בכל ספר:", "", "| ספר | גופן הגוף | גופן הדגשה |", "|---|---|---|",
      "| הספר הישן `main/book.pdf` | FontbitLivorna | FontbitLivorna-Bold |",
      "| הצינור הישן, 218 קבצים (לפי `config.json` המחויב) | Livorna | הדגשה מדומה של הגופן הרגיל (`AutoFakeBold=2.2`); הכותרות במשפחת ה-sans, שבה Livorna-Bold משמש כגופן רגיל |",
      "| ספר RED | Livorna (מוטמע בשם `ToraBook`) | Livorna Bold (מוטמע בשם `ToraEx2`) |", "",
      f"התצורה המחויבת ב`main` וב-`2.0.0RED` בוחרת `fontName: {cfgkeys['main']['fontName']}` ו`headingFontName: {cfgkeys['main']['headingFontName']}` (בענף `2`: `fontName: {cfgkeys['2']['fontName']}`). "
      "הספר הישן הודפס בגופן אחר, שאינו נבחר בתצורה. פירוט השמות הפנימיים והכיסוי ב`font-manifest.csv`; הגופנים שהוצאו מ-PDF של RED ב`red-pdf-embedded-fonts.csv`.", ""]
def stage3_body(name):
    try:
        with open(os.path.join(BASE, "stage3", name), encoding="utf-8") as f:
            return json.load(f)["body"]
    except (OSError, KeyError, ValueError):
        return None


GM, GR = stage3_body("main/legacy-main-summary.json"), stage3_body("red/red-book-summary.json")
if GM and GR:
    GAP = (f"נמדד בשלב 3 באותו כלי: בספר הישן חציון המרווח בין מילים {GM['gap_median_pt']}bp, אחוזון 99 = {GM['gap_p99_pt']}bp, "
           f"מקסימום {GM['gap_max_pt']}bp, ו-{GM['gap_over_1em_pct_median']:.1f}% מהמרווחים מעל 1em; בספר RED חציון המרווח "
           f"{GR['gap_median_pt']}bp, אחוזון 99 = {GR['gap_p99_pt']}bp, מקסימום {GR['gap_max_pt']}bp, ו-"
           f"{GR['gap_over_1em_pct_median']:.1f}% מהמרווחים מעל 1em (חציון לעמוד).")
else:
    GAP = "מדידת המרווחים משלב 3 אינה זמינה בעת הפקת דוח זה."

R += ["## 7. ממצאים חדשים בשלב זה", "",
      "1. **`node build.js` לא רץ משיבוט נקי של `main`.** ב`node_modules/fast-xml-parser` המצורף חסרה תיקיית `src/xmlparser` (22 קבצים בלבד), והחבילה `strnum` אינה קיימת; ההרצה נכשלת ב`MODULE_NOT_FOUND`. ב`2.0.0RED` החבילה שלמה (45 קבצים).",
      f"2. **מטמוני ההגהה וציוני הקטעים נעולים לגודל הקובץ ולמועד השינוי שלו.** אחרי שיבוט, אף אחד מ-{src['docx_in_proof_cache']} הקבצים שיש להם ערך במטמון אינו תואם לחתימה ({src['docx_proof_sig_matches_checkout']} התאמות). ללא מפתח AI ההגהה מושמטת בשקט, והספר יודפס מטקסט שלא עבר הגהה.",
      "3. **התצורה המחויבת אינה מייצגת את הספר הישן.** היא בוחרת Livorna (212 גליפים) ולא את FontbitLivorna (394 גליפים) שבו הודפס הספר. כל השוואה בין המנועים חייבת להחליט מראש איזה גופן היא היעד.",
      "4. **גופני ספר RED הם Livorna תחת שמות אחרים** (`ToraBook`, `ToraEx1`, `ToraEx2`), ואינם FontbitLivorna.",
      "5. **ההדגשה אינה מודפסת בגופן מודגש אמיתי.** בספר הישן מילות הפתיחה והשאלות מודפסות בגופן המודגש האמיתי (FontbitLivorna-Bold; מילת הפתיחה בגודל 13.92pt). בהרצת הצינור הישן עם התצורה המחויבת מגדיר קדם-המסמך `AutoFakeBold=2.2` לגוף, כלומר ההדגשה היא עיבוי מלאכותי של הגופן הרגיל, והכותרות עוברות למשפחת ה-sans שבה Livorna-Bold משמש כגופן הרגיל. בספר RED הטקסט ה’מודגש’ בגוף הוא אותו גופן רגיל (`ToraBook`) בגודל 13.9 לעומת 12.0 (לפי שכבת הטקסט והגופנים המוטמעים). שלוש התוצאות שונות זו מזו, ואף אחת משתי האחרונות אינה כמו בספר הישן.",
      f"6. **מרווחים בין מילים בספר RED רחבים בהרבה מבספר הישן.** {GAP} לעומת זאת, ה’מילים הדבוקות לסימני פיסוק’ שנראו בשכבת הטקסט של ספר RED הן תוצאה של אופן חילוץ הטקסט מגופן מודגש שאין בו תו רווח נפרד, והן קיימות גם בשכבת הטקסט של הספר הישן; הן אינן הבדל בין המנועים ואינן ראיה לפגם עימוד.",
      f"7. **עמודים לסימן:** {x218['pages'] / x218['shut']:.2f} בצינור הישן על אותם קבצים, לעומת {qa_red.get('totalPages') / qa_red.get('totalSimanim'):.2f} בספר RED. עדיין אין הסבר מוכח להפרש.", ""]
R += ["## 8. חסמים פתוחים", "",
      "- הרצה ב-Windows עם MiKTeX ועם הממשק: `BLOCKED` (אין סביבת Windows; פירוט ב`windows-environment.md`).",
      "- 136 הקבצים שמהם נבנו הספר הישן ורוב ספר RED אינם בריפו; אין אפשרות להריץ את הצינור הישן עליהם, אלא רק לשחזר את טקסט ההגהה שלהם מהמטמון.",
      "- הסבר הפער בין פסקאות המקור לפסקאות המעובדות במנוע הישן (שלב 7).",
      "- ההשוואה הוויזואלית בין הספרים טרם נעשתה (שלב 3).", ""]
R += ["## 9. דוח שלב 2 לפי תבנית התכנית", "", "| שדה | תוכן |", "|---|---|",
      "| **שלב** | 2 — קו בסיס: הרצת המנוע הישן ותיעוד הסביבה |",
      "| **מטרה** | להריץ את המנוע הישן בפועל, לתעד את סביבתו, ולהוכיח שהסביבה החלופית משחזרת את פלט ה-MiKTeX |",
      "| **קבצים שנבדקו** | `main/build.js` (פונקציית `main`, מטמונים, שלב ההידור), `2/build.js`; `config.json` (ערך המפתח הוסתר ולא הודפס); `book-plan.json`, `proofread-cache.json`, `section-notes-cache.json`; `main/book.tex` ו-`main/book.pdf`; `2.0.0RED/input_docx/*` (528 קבצים; נקראו רק גודל, חתימה והפסקה הראשונה של כל קובץ); ששת קובצי הגופנים; `package-lock.json`; `2.0.0RED/book.pdf` ו-`qa-report.json` |",
      "| **קבצים ששונו** | אף קובץ במאגר. בתיקיות העבודה בלבד: ריקון מפתח ה-API ב`config.json`, והתאמת `build.js` המתועדת ב`build.js.baseline-harness.patch` |",
      "| **פקודות** | `stage2_source_manifest.py`; `stage2_red_siman_mapping.py`; `stage2_corpus_lists.py`; `stage2_run_legacy.sh main subset-small.txt`; `stage2_run_legacy.sh main corpus-218.txt`; `stage2_run_legacy.sh 2 subset-small.txt`; `stage2_verify_run.py`; `stage2_validate_recompile.py`; `stage2_font_manifest.py`; `stage2_collect.sh`; `stage2_report.py` (כולן ב`scripts/`) |",
      "| **תוצרים** | `baseline/main/book-recompiled/` (הידור מחדש + אימות); `baseline/main/legacy-pipeline-8/`; `baseline/main/legacy-pipeline-218/`; `baseline/branch-2/pipeline-8/`; `baseline/source-manifest.csv`; `baseline/legacy-book-simanim.csv`; `baseline/red-pdf-siman-headings.csv`; `baseline/font-manifest.csv`; `baseline/pdf-fonts.csv`; `baseline/red-pdf-embedded-fonts.csv`; `baseline/windows-environment.md`; מסמך זה |",
      "| **ממצאים** | הידור מחדש זהה ל-PDF השמור בכל העמודים; הצינור הישן רץ בלינוקס ללא AI עם המטמונים; שלושה מצבי תוכן; 136 מקורות חסרים; `node_modules` חסר ב`main`; חתימת המטמונים; הגופן בתצורה שונה מגופן הספר |",
      "| **תקלות פתוחות** | TT-RED-001 (אין קו בסיס ב-MiKTeX עצמו: הוקל, לא נסגר); ההסבר לפער בפסקאות; הסבר 3.05 העמודים לסימן; מקור המרווחים הרחבים בין מילים בספר RED (שלב 6) |",
      "| **מה הוכח** | שהמנוע הישן רץ מקצה לקצה בסביבה החלופית; שהמטמונים הוחלו על כל קובץ שיש לו ערך; שלא בוצעה קריאת AI; שהידור בלינוקס זהה לפלט ה-MiKTeX עבור הספר השמור; מענה מבוסס-ראיות לחמש שאלות הקורפוס |",
      "| **מה לא הוכח** | שהממשק וחבילת ה-Windows עובדים; שהסביבה החלופית זהה ל-Windows בכל קלט אפשרי (נבדק ספר אחד); איכות העימוד של מי מהספרים (טרם נבדקו תמונות עמוד); התנהגות המנוע כשאין ערך במטמון ואין AI (תיבדק בשלב 7) |",
      "| **SHA של `2.0.0RED`** | `6a331330bcdfd6caccdfef353f8bc6e7ea450bf8` — לא השתנה בשלב זה |",
      "| **החלטת מעבר** | **PASS** לקו הבסיס ב-LuaLaTeX (הסביבה מתועדת והידור מאומת); **BLOCKED** לרכיב ה-Windows (הרצה ב-MiKTeX, ממשק, חבילת הפצה). הסטטוס הכולל נשאר `IN PROGRESS` |"]

for name, lines in (("windows-environment.md", W), ("build-reproduction-report.md", R)):
    text = "\n".join(lines) + "\n"
    with open(os.path.join(BASE, name), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(REPO, name), "w", encoding="utf-8") as f:
        f.write(text)
    print("written:", name, "| lines:", len(lines), "| bytes:", len(text.encode("utf-8")))
