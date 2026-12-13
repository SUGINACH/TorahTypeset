# TorahTypeset — 2.0.0RED

מערכת סידור ספרי שו"ת תורניים — מנוע העימוד RED (החלפה מלאה של MiKTeX/LuaLaTeX).

## מה השתנה בגרסה זו (2.0.0RED)

- **MiKTeX הוסר כליל.** אין עוד תלות ב-LaTeX/LuaLaTeX — התיקייה `miktex/` נמחקה, ואין יצירת `book.tex` והידור חיצוני.
- **מנוע העימוד: RED** (מתוך `Tora_Book_Typesetter_Red_Work_2`) — מנוע עימוד תורני RTL שנכתב מאפס, אפס תלויות ריצה, המוטמע כמלא בתיקיית `red-engine/`.
- **כל ההגדרות מ-config.json נשמרות וממשיכות לנהוג** — אותו UI (index.html + ui-server.js), אותם פקדים, אותם פרופילים, אותו מסלול בנייה (`node build.js`).
- פלט ה-PDF נוצר ישירות על ידי המנוע (PDF 1.4, גופנים מוטמעים ומצומצמים, סימניות, קישורי תוכן-עניינים).

## מיפוי עימוד MiKTeX → RED

| רכיב TorahTypeset | מימוש במנוע RED |
|---|---|
| עמוד/שוליים/טורים (geometry) | מפרט גיאומטריה מחושב מהתצורה (`red-renderer.js`) |
| `\torahpart` (כותרת חלק) | שער חלק — H1 (`heading-1-mode: sub-shaar`) |
| `\torahhalacha` (כותרת הלכה) | פס חוצה-טורים — H3 (`heading-3-mode: full-width`) |
| `\simanheader` (סימן + שאלה) | עמוד פתיחת-סימן + פס "סימן" + כותרת ה-H2 = השאלה, בתיבה מוצללת/ממוסגרת לפי questionBoxStyle |
| `\torahpar`/פותחת (מילה ראשונה מוגדלת) | `first-word-mode: drop` |
| `\torahsubhead` (כותרות-משנה) | H5 בטור |
| `\torahsidemark` (ציוני צד) | הערות-צד — H7 |
| `\footnote` | הערות שוליים עם סמני גימטריה (תוחמים פרטיים) |
| fancyhdr (כותרת ספר + הלכה + עמוד) | סלוטי כותרת עליונה (recto/verso) |
| תוכן העניינים | מנוע ה-TOC של RED (רמות 0–3) |
| מפתח העניינים | ייצור דו-שלבי עם מספרי עמודים מהמעבר הראשון |
| `\torahornament` (עיטורי סיום) | עיטורי סיום וקטוריים ב-decorateTorah |
| מסגרות עמוד/שער | עיטורי מסגרת וקטוריים |

שבירת השורות נעשית כעת במנוע Knuth-Plass של RED (מותאם לעימוד תורני, כולל איזון טורים ושמירת אלמנות/יתומים) — ולכן אינה זהה ביט-לביט לפלט LuaLaTeX ההיסטורי, מכוונת.

## הרצה

```bash
npm install            # פעם אחת (adm-zip, fast-xml-parser — לקריאת DOCX)
node ui-server.js      # ממשק מלא בדפדפן (http://localhost:4173)
# או ישירות:
node build.js          # בניית book.pdf מקבצי input_docx
node build.js --from-caches   # (בדיקה) בנייה מהמטמונים בלי DOCX
```

## שינויים פנימיים במנוע (מסומנים "TorahTypeset 2.0.0RED")

- `red-engine/core/imud-geometry.js` — גאומטריה מחושבת מהתצורה במקום קבועי A4 (מפרט גלובלי לפני טעינה).
- `red-engine/layout/structural-stamps.js` — פס "סימן" עם קידומת/גרשיים לפי הגדרות.
- `red-engine/core/pipeline.js` — הקשר כותרת רצה לפי מיפוי ההלכות (H3).
- `red-engine/output/shaar-content.js` — שער ראשי ושער חלקים מהתצורה.
- `red-engine/decoration/gate-design.js` — ביטול אמנות שער מובנית בפרופיל Torah.
- `red-engine/decoration/folio.js` — גימטריה מעל 999 במוסכמת המאות החוזרות (1000=תתר).
- `red-engine/output/pdf-writer.js` — עיטורי רקע (zOrder שלילי) לפני הטקסט.
- `red-engine/audit/stage-snapshots.js` — הועתק מ-red-build/src/audit.

הגרסה ההיסטורית המבוססת MiKTeX נשארת בענף `main`.
