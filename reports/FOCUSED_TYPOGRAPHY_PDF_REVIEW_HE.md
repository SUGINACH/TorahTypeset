# ביקורת PDF ממוקדת — TorahTypeset 2.0.0RED

תאריך: 15 בדצמבר 2026  
ענף: `2.0.0RED`  
HEAD: `e772db7a4e8c38d02dca2bf528d81996589a8886`

## החלטה

**BLOCKED — לא נוצר PDF לאחר התיקונים.** לכן אין כאן PASS חזותי ואין טענה שהריווחים, תוכן העניינים, השער או הכותרות העליונות תוקנו חזותית.

הקובץ `book.pdf` שקיים בריפו הוא תוצר קודם לשינויי הקוד מ-15 בדצמבר. הוא אינו משמש לבדיקה שלאחר התיקון, ואין להשוות אותו כאילו נבנה מה-HEAD הנוכחי.

## מה נבדק ללא PDF חדש

1. **רווחים אופקיים:** נבדק קוד המקור של `separatorOf`/`glueItemFor` וקוד gap mapping ב-`materialize.js`. נכתב תיקון source-empty glue ואבחון fallback; לא חושבו מדדי gap מהפלט.
2. **רווחים אנכיים:** נבדקו macros ישנים וזרימת DP. המיפוי לפי תפקיד בלוק נבדק בפונקציות mapper ל-12pt ול-14pt. זו בדיקת חישוב, לא מדידת עמוד.
3. **TOC:** נבדקו שני מסלולי הטבעה בקוד, עטיפת הכותרת, מנגנון מעבר עמוד, baseline/pitch קלאסי מול אטלס עמודים3–8 וקריאות resolve של page targets. לא נוצרו renders.
4. **שער ראשי:** נבדקו baseline anchors, frame vector/rect geometry וקובצי הגופן לפי אטלס עמוד1. תוקן משקל גופן קידומת המחבר. אין render חדש של השער.
5. **כותרות עליונות:** נבדקו baseline56.17bp, rule55.69bp, עובי0.95pt, recto/verso slot mapping וצריכת PageModel המשותף ב-DOM/PDF. אין render חדש של עמוד זוגי/אי-זוגי.

## מה לא בוצע

- `node build.js --from-caches` — NOT RUN.
- PDF חדש מ-HEAD הנוכחי — NOT GENERATED.
- page count / page size / embedded fonts / extracted text — NOT RUN.
- gap distributions after fix — NOT RUN.
- render PNG ב-200 DPI, side-by-side ו-overlay — NOT RUN.
- DOM מול PDF על אותו page model — NOT RUN.
- בדיקות דטרמיניזם בין שתי בניות — NOT RUN.

## סביבת הריצה והחסם

ה-repository מכיל את `proofread-cache.json`, `section-notes-cache.json`, `book-plan.json`, קובצי fonts ו-`input_docx/`. אולם סביבת ההרצה המקומית הזמינה בשיחה אינה מכילה checkout של הענף או Node. ניסיון `git ls-remote` נכשל ב-`Could not resolve host: github.com`; הורדת archive בינארי לא הצליחה. GitHub connector מספק פעולות קריאה/כתיבה לקובצי טקסט, אך אינו מספק כאן הרצת `node build.js` על working tree.

לא נוצרו מדדי after מלאכותיים. פירוט המספרים ההיסטוריים מול התוצרים השמורים נמצא ב-`FOCUSED_TYPOGRAPHY_METRICS.csv`.

## עמודים שחייבים להיכלל בביקורת לאחר יצירת PDF חדש

| קבוצה | עמודים/תוכן |
|---|---|
| שער | עמוד1 — קידומת/שם מחבר, title/subtitle, frame/ornaments |
| ריק | עמוד2 |
| TOC | כל עמודי TOC החדשים; להשוות ל-atlas הישן 3–8 |
| כותרות עליונות | זוג recto/verso מקביל ל-atlas הישן 132/133 |
| פתיחת חלק/הלכה | עמוד פתיחת חלק, H3, H5, inline tag |
| גוף | עמוד עם פסקאות רגילות, שורות קצרות/אחרונות, drop-word |
| הגנות | עמוד עם band/float והערות שוליים/צד אם קיימים |
| קצוות | עמוד צפוף/דליל, סוף סימן וסוף חלק |
| חריגים | כל שורות gap fallback וכל diagnostic overflow ב-PDF החדש |

## קריטריון סגירה

הדוח יוכל להשתנות ל-PASS רק לאחר יצירת PDF חדש מאותו snapshot של caches/config/fonts, הפקת `stage3_legacy_metrics.py` לאותו PDF, בדיקת טקסט/גופנים/עמודים, רינדור PNG והשוואה חזותית ל-atlas. עד אז מצב המוקדים הוא **CODE CHANGES PUSHED / PDF REVIEW BLOCKED**.