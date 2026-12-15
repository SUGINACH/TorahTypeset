# ביקורת סיבתית ממוקדת — TorahTypeset 2.0.0RED
תאריך: 15 בדצמבר 2026
ענף: `2.0.0RED`
HEAD שנבדק: `bad8a3e5537eb571c46613f56aa8d323ff5625c6`
נקודת ייחוס קודמת: `4f028848d90509a0cb1695599207d4014d572ca8`

## היקף ומגבלות הביקורת
נבדקו מסלולי הקוד של רווחי מילים, רווחים בין בלוקים, יצירת תוכן העניינים, יצירת השער הראשי והכותרות העליונות. הבדיקה נעשתה בקריאת קוד ובקריאת diffs דרך GitHub. לא הורצו build, בדיקות תוכנה או יצוא PDF בשלב זה, בהתאם לסדר העבודה שנקבע. לא נערכה עדיין השוואה חזותית של PDF חדש מול הייחוס.

## ממצאים סיבתיים

### H-01 — רווח חזותי במקום שבו אין מפריד במקור
**חומרה:** גבוהה; משפיע על מעברי פריטים בתוך שורה.

- `red-engine/line/line-items.js`, `separatorOf()` מחשבת את המפריד בין פריטים לפי טווחי המקור. כאשר `nextStart === prevEnd`, מתקבל `sep === ''`.
- באותה יחידה, `glueItemFor()` מדדה עד כה תמיד את המחרוזת `' '`, בלי קשר ל-`sep`. לכן גבול פריטים רציף ללא תו רווח קיבל רוחב של רווח רגיל במנוע השבירה ובהקצאת ה-LineModel.
- הדבר אפשרי במודל בפועל: `red-engine/model/document-model.js`, `runsToItems()` מפרידה בין פריטי טקסט, תמונות ופריטים אטומיים/סמני הערות; לכל אחד טווח מקור משלו. לכן גבול רציף בין פריטים הוא מצב תקין ולא הנחה היפותטית.
- ההשפעה המדויקת על שיעור הרווחים החריגים בקובץ הספר לא הוכחה בלי build חדש, אך אי-ההתאמה בין המפריד המקורי לבין רוחב ה-glue מוכחת בקוד.

**תיקון שנכתב בשלב 1:** `glueItemFor()` מודדת רווח בודד רק כאשר `sep` אינו ריק; כאשר `sep === ''`, רוחב ה-glue הוא אפס. גבול השבירה נשמר, וכך לא שונתה מדיניות השבירה או מבנה LineModel. `internalGlueFor()` לא שונתה, משום שהיא מייצגת הצמדה אטומית/NBSP מכוונת.

### H-02 — fallback של מיפוי הקצאות gaps ללא אבחון
**חומרה:** גבוהה; עלול להסתיר חוסר התאמה בין LineModel למילות PageModel.

- `red-engine/core/materialize.js`, `lineWidthsFromModel()` מפיקה רוחבי מילים ואת `gapWidths` מה-LineModel. גבול `breakGlue` של band מטופל כגבול מילה ללא רווח נראה; התיקון ב-commit `4f028848` מוסיף `flushWord()` בגבול זה, והוא תואם את מודל תתי-השורות.
- ב-`projectLine()`, כאשר מספר ההקצאות אינו תואם למספר גבולות המילים, הקוד מחליף את כל ה-gaps ברווח טבעי. זה מונע מתיחה בלתי מוגבלת, אך עד שלב זה לא נרשם אבחון ייעודי שמאפשר לזהות את השורות והסיבה.
- המתיחה עצמה ב-`red-engine/line/line-model.js` מוגבלת לקיבולת ה-glue החיצוני; לא נמצאה הצדקה לשנות את יחס המתיחה הכללי.

**תיקון שנכתב בשלב 1:** נשמר fallback הרווח הטבעי הקיים למסלולים מורחבים (למשל מילים צפות), אך נוסף רישום `materialize-fallback-gap-mapping` הכולל עמוד, סוג עמוד, טור, מקטע הקרנה, tokenId, סוג שורה, מספר מילים, מספר מילות float, מספר gaps צפוי/במודל וקטגוריית סיבה. שלושת מסלולי ההקרנה (spanning, mid-band, column) מעבירים את ההקשר ל-`projectLine()`.

### V-01 — מיפוי הרווח האנכי של TorahTypeset חסר במתאם
**חומרה:** בינונית; אי-התאמה מוכחת, אך אינה מסבירה לבדה רווח מוגזם.

- `red-renderer.js`, `configToRedSettings()` מעבירה את `lineSpacingFactor` אל `body-line-height`, אך אינה ממפה את `config.paragraphGapEm` ואינה מגדירה `grid-block-gap-pct`.
- `settings-registry.js` מספקת ברירת מחדל `grid-block-gap-pct=2`; `column-flow.js` מחשב `blockGapPx = round((pct/100) * lineH * 10)`. בפועל זהו gap כללי קטן יחסית לגובה השורה, ולא 0.48em.
- במנוע הישן, `build.js` מגדיר מרווחים נפרדים לפי תפקיד: פסקאות גוף/short-paragraph סביב 0.48em; פרוזה 0.5em; front matter 0.52em; כותרות, תגיות ופתיחות משתמשות בערכים נפרדים.
- לכן חסר מיפוי legacy אמיתי לכל סוג בלוק, אך אין ראיה שה-gap הכללי הנוכחי גדול מדי. החלת 0.48em גלובלי תהיה תיקון לא בטוח ועלולה להגדיל רווחים בכותרות/הערות/פרוזה או ליצור gap כפול.

**הכרעה:** לא שונה עדיין. נדרש למפות את סוגי הבלוקים בפועל ואת כל צרכני `gapBeforePx` לפני שינוי.

### T-01 — תוכן העניינים בנוי בשני מסלולי הטבעה שונים
**חומרה:** גבוהה מבחינת תוצאת הספר; סיבת התקלה החזותית טרם הוכחה.

- `red-engine/decoration/toc-builder.js` בונה רשומות היררכיות ומחלק אותן לעמודים; הוא מטפל ב-entry, inlineItems, groups ו-stream-cont.
- `red-engine/layout/structural-stamps.js`, `stampTocLayout()` מפעילה מסלול `classicSimpleRows` לרשומות פשוטות ברמות 1–3, ומסלול כללי לזרמים/קבוצות/עטיפות.
- במסלול הקלאסי יש עוגני baseline ו-pitch מפורשים; במסלול הכללי גובה הורה/זרם מחושב באמצעות `TOC_STREAM_ROW_H`, `TOC_STREAM_PITCH` ו-`TOC_STREAM_BLOCK_MARGIN`.
- `wrapTitle()` ב-`toc-builder.js` מוגבלת לשתי שורות ומייצרת `…` וממצא כאשר הכותרת ארוכה יותר. זהו סיכון תכנוני שמחייב בדיקה מול הכותרות שבספר, לא הוכחה שכותרת מסוימת נקטעה בתוצר הנוכחי.
- אין בסיס לשינוי היררכיית הנתונים: `torahTocStructure` בונה חלקים, הלכות וסימנים מנתוני `context.structured`; תיקוני ה-commits `69f9bc2`, `d40b814`, `591855b` מטפלים במיפוי היררכיה, tocTitle, גימטריה ועמוד יעד ההלכה הראשונה.

**הכרעה:** אין לשנות כרגע גדלים/הזחות/עוגנים ללא PDF חדש. השלב הבא הוא אימות כל רשומה ומבנה wrap/continuation מול atlas העמודים 3–8, ואז תיקון ממוקד אם יימצא פער.

### C-01 — השער הראשי
**חומרה:** גבוהה מבחינת עמוד הפתיחה; קוד המיקום קיים, תוצאתו טרם אומתה מחדש.

- `red-renderer.js`, `configToShaarSpec()` מעבירה את חמשת עוגני ה-baseline המדודים (241.73, 276.60, 307.03, 448.12, 474.30 bp), מותאמים לגובה העמוד ביחס ל-728.5bp.
- `red-engine/output/shaar-content.js`, `buildShaarBlocks()` מעבירה את `baselinePx` ואת משפחות הגופן לבלוקי השער.
- `red-engine/layout/structural-stamps.js`, `stampShaarLayout()` מחשבת top מתוך baseline ו-ascent של הגופן; baseline מדוד הוא סמכותי ואינו מוזז על ידי collision clamp.
- לכן אין כרגע ראיה שמצדיקה offset שרירותי נוסף. יש לבדוק את תמיכת שתי ההקרנות ב-`shaarLayout`, את מסגרות `titlePageStyle` ואת ההתאמה ל-atlas לאחר build.

**הכרעה:** אין שינוי גיאומטרי בשלב 1.

### R-01 — הכותרות העליונות
**חומרה:** גבוהה מבחינת עקביות כל עמודי הגוף; הקוד מכיל baseline מדוד, תוצאתו טרם אומתה מחדש.

- `configToGeometrySpec()` מחשבת baseline מתוך 56.17bp מראש העמוד עם התאמת השול העליון.
- `headers-builder.js` קובעת את מקורות הסלוטים לפי צד פיזי recto/verso.
- `stampHeaderSlots()` מודדת את הטקסט בגודל הגופן של הסלוט, שומרת `baselineY` משותף, ומעבירה את הגופן/היישור/ה-ascent. הקוד מציין שהכותרת אמורה להיות מעל קו ההפרדה.
- סדר recto/verso במתאם תואם את ההיפוך הפיזי שבמפרט הישן; קו ומעוין מנוהלים בנפרד כ-decoration של PageModel.

**הכרעה:** אין שינוי baseline בשלב 1. נדרש לוודא שה-DOM וה-PDF צורכים את אותו `headerSlotGeo`/PageModel ואת אותו decoration, ולבדוק דפי recto/verso בפועל.

## נתוני baseline שנקראו
- PDF ישן: 251 עמודים; עמוד B5 JIS בגודל 515.91 × 728.50bp; רוחב בלוק 374.18bp; רוחב טור 177.88bp; gutter 18.41bp.
- רווחי מילים ב-PDF הישן: median 2.82bp, p90 4.29bp, p99 5.71bp, max 11.50bp; 0% מעל 1em.
- מדדי RED שמורים: median 14.17bp, p99 25.61bp, max 145.67bp ו-71% מעל 1em. אלה מדדים מתוצרים שמורים, לא בנייה חדשה מאותו snapshot של 353 סימנים מול אותו PDF ישן בן 251 עמודים; לכן הם אינדיקציה לפער ולא מדד before/after של תיקון זה.
- Atlas הישן מגדיר TOC בעמודים 3–8, כותרת 18pt, היררכיית חלק/הלכה/סימן, leaders, עמודונים בגימטריה; וכן זוג דפי recto/verso 132–133 לכותרות.

## קבצים שנבדקו (בין היתר)
`red-renderer.js`; `red-engine/model/document-model.js`; `red-engine/line/line-items.js`; `red-engine/line/line-model.js`; `red-engine/typography/kp-linebreak.js`; `red-engine/core/materialize.js`; `red-engine/core/pipeline.js`; `red-engine/layout/dp-planner.js`; `red-engine/decoration/toc-builder.js`; `red-engine/layout/structural-stamps.js`; `red-engine/output/shaar-content.js`; `red-engine/decoration/shaar-pages.js`; `red-engine/decoration/headers-builder.js`; `red-engine/layout/furniture-geometry.js`; `baseline/legacy-layout-spec.md`; `baseline/legacy-pdf-metrics.csv`; `baseline/legacy-page-atlas/atlas-index.csv`; `baseline/scripts/stage3_legacy_metrics.py`.

## מצב שלב 1
הוכח בקוד: גבול מקור ריק מקבל רוחב רווח מלא; fallback מיפוי gaps לא רשם אבחון ייעודי; חמשת עוגני השער וה-baseline של הכותרות העליונות קיימים בקוד.
נכתב: תיקון רוחב glue ריק ואבחון fallback של gap mapping.
טרם הוכח: תוצאת PDF/DOM לאחר התיקון, שכיחות fallback בפועל, שיעור השיפור במדדי רווחים, התאמת TOC/שער/כותרות בפלט חדש, ומעבר סוויטות הבדיקה.
