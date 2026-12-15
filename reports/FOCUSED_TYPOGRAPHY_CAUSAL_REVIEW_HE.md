# ביקורת סיבתית ממוקדת — TorahTypeset 2.0.0RED
תאריך: 15 בדצמבר 2026
ענף: `2.0.0RED`
HEAD שנבדק: `e772db7a4e8c38d02dca2bf528d81996589a8886`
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

### V-01 — מיפוי רווחים אנכיים לפי תפקיד בלוק

**חומרה:** גבוהה; אי-התאמת מיפוי מוכחת ותיקון per-role נדחף.

- המקור הישן מגדיר `torahpar`/`torahshortpar` לפי `config.paragraphGapEm` (ברירת מחדל 0.48em), `torahfrontpar` כ-0.52em ו-`torahprosepar` כ-0.5em. `torahsubhead` מוסיף 0.85em לפניו ו-0.25em אחריו. `torahinlinetag` מוסיף 0.55em לפניו ו-vspace שלילי אחרי; הפסקה הבאה מפעילה `addvspace(paragraphGapEm)`. `torahhalacha` מוסיף 0.5em לפני ו-0.35em אחרי.
- לפני התיקון המתאם לא העביר את `paragraphGapEm`; RED השתמש ב-`grid-block-gap-pct=2`, כ-0.272em בשורת 1.36em, והחיל את אותו gap גנרי על סוגי בלוקים שונים.
- נוספו מפתחות פנימיים בפרופיל TorahTypeset בלבד, ללא פקדי UI: gap גוף/front/prose/subhead/inline-tag/H3 ו-H3-follow. המתאם מעביר את `config.paragraphGapEm` הקיים ואת קבועי המאקרו הישנים. כאשר `torah-spacing-profile` כבוי, מנוע RED העצמאי ממשיך להשתמש בערכי ברירת המחדל שלו.
- `pipeline.js` מתייג פסקאות body/front/prose/inline-tag-following. פסקאות custom-style, footnote/endnote ובלוקים שלא סווגו במפורש נשארים במסלול RED הכללי.
- `dp-planner.js` משתמש באותה פונקציית gap בהצבה ובהערכת קיבולת: `ensureRoomFor`, `pushLines`, `simulatePageFit`, פיצול, reserve להערות וליווי כותרות. המרת em→px מתבצעת לפי גודל גוף pt×96/72.
- **inline tag:** `addvspace` ב-LaTeX אינו מצטבר עם ה-vspace הקודם; כאשר ה-skip החדש גדול הוא מחליף אותו. לכן אחרי vspace שלילי, ה-`addvspace(paragraphGapEm)` של הפסקה הבאה נותן את מלוא `config.paragraphGapEm` (0.48em כברירת מחדל), ולא 0.28/0.33em. מפתח follow ממופה כעת לערך config המלא.
- **H3:** בפרופיל TorahTypeset, top pad של פס H3 מחושב כ-0.5em ו-tail כ-0.35em לפי גודל הגוף. `bandTotal`, סף הקיבולת, רשומת הזנב ו-`titleTopPadPx` צורכים אותם helpers. פסקת הגוף שאחריו מוסיפה רק את ההפרש הדרוש עד 0.48em; H5 שאחריו מוסיפה רק את היתרה עד 0.85em. כשהפרופיל כבוי חוזה RED העצמאי נשאר 8px+4px+4px.
- בדיקות mapper ממוקדות: 12pt → H3 top8/tail6/body gap8; 14pt → top9/tail7/body gap9. אחרי H3, הרווח הכולל עד פסקת גוף הוא 8px/9px; עד H5 הוא 14px/16px. אלה חישובי mapper מעוגלים, לא מדידות PDF.

**סטטוס אימות:** מיפוי ותחביר עברו. PDF חדש לא נבנה; אין עדיין מדדי before/after או הוכחה חזותית של הרווחים בכל סוגי העמודים.
### T-01 — תוכן העניינים בנוי בשני מסלולי הטבעה שונים
**חומרה:** גבוהה מבחינת תוצאת הספר; סיבת התקלה החזותית טרם הוכחה.

- `red-engine/decoration/toc-builder.js` בונה רשומות היררכיות ומחלק אותן לעמודים; הוא מטפל ב-entry, inlineItems, groups ו-stream-cont.
- `red-engine/layout/structural-stamps.js`, `stampTocLayout()` מפעילה מסלול `classicSimpleRows` לרשומות פשוטות ברמות 1–3, ומסלול כללי לזרמים/קבוצות/עטיפות.
- במסלול הקלאסי יש עוגני baseline ו-pitch מפורשים; במסלול הכללי גובה הורה/זרם מחושב באמצעות `TOC_STREAM_ROW_H`, `TOC_STREAM_PITCH` ו-`TOC_STREAM_BLOCK_MARGIN`.
- `wrapTitle()` הייתה מוגבלת לשתי שורות וקטעה את יתרת הכותרת; Stage 2 הסיר את המגבלה ואת ה-`…`, ושומר כעת את כל המילים עם עטיפה טבעית. לאחר הדחיפה נמצאה שגיאת escaping ב-regex שמנעה זיהוי רווחים; היא תוקנה ב-commit `d43b6672acff8052ba92c497f4ab8c3f95006be5` ונבדקה בדוגמת 15 מילים.
- אין בסיס לשינוי היררכיית הנתונים: `torahTocStructure` בונה חלקים, הלכות וסימנים מנתוני `context.structured`; תיקוני ה-commits `69f9bc2`, `d40b814`, `591855b` מטפלים במיפוי היררכיה, tocTitle, גימטריה ועמוד יעד ההלכה הראשונה.

**הכרעה:** אין לשנות כרגע גדלים/הזחות/עוגנים ללא PDF חדש. השלב הבא הוא אימות כל רשומה ומבנה wrap/continuation מול atlas העמודים 3–8, ואז תיקון ממוקד אם יימצא פער.

### C-01 — השער הראשי
**חומרה:** גבוהה מבחינת עמוד הפתיחה; קוד המיקום קיים, תוצאתו טרם אומתה מחדש.

- `red-renderer.js`, `configToShaarSpec()` מעבירה את חמשת עוגני ה-baseline המדודים (241.73, 276.60, 307.03, 448.12, 474.30 bp), מותאמים לגובה העמוד ביחס ל-728.5bp.
- `red-engine/output/shaar-content.js`, `buildShaarBlocks()` מעבירה את `baselinePx` ואת משפחות הגופן לבלוקי השער.
- `red-engine/layout/structural-stamps.js`, `stampShaarLayout()` מחשבת top מתוך baseline ו-ascent של הגופן; baseline מדוד הוא סמכותי ואינו מוזז על ידי collision clamp.
- לכן אין כרגע ראיה שמצדיקה offset שרירותי נוסף. יש לבדוק את תמיכת שתי ההקרנות ב-`shaarLayout`, את מסגרות `titlePageStyle` ואת ההתאמה ל-atlas לאחר build.

**תיקון גופן:** אטלס עמוד 1 מראה קידומת מחבר ב-FontbitLivorna רגיל ושם מחבר ב-FontbitLivorna-Bold. נוספו `prefixFont: TorahBody` לקידומת; `authorFont: TorahBold` נשאר לשם המחבר (commit `5693cfc3d06353fd5f6eae1b6e185626de3cdefb`). לא שונו baseline או frame.

**הכרעה:** אין שינוי גיאומטרי; תיקון הגופן ממוקד ונדרש אימות PDF.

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

## שלב 2 — שימור כותרות TOC ארוכות ומניעת אובדן טקסט

**ממצא סיבתי שהוביל לתיקון:**
- `red-engine/decoration/toc-builder.js`, `wrapTitle()` הגבילה כל כותרת לשתי שורות. במעבר לשורה שלישית, יתרת המילים הושמטה, ובסוף השורה השנייה נוסף `…`.
- מנגנון גובה הרשומה כבר מחשב את `heightPx` לפי `wrapped.lines.length`; חותמת ה-TOC הקלאסית עוברת על כל `lineTexts` ומקדמת baseline לפי מספר השורות. לכן לא היה צורך להקטין גופן, לשנות רוחב טור או להמציא offset כדי לשמר כותרת ארוכה.
- מנגנון מעבר העמודים מציב את הרשומה בשלמותה בעמוד הבא כאשר אינה נכנסת בשארית העמוד. אם מילה יחידה רחבה מכל רוחב הרשומה, אי אפשר לשבור אותה בגבול מילה; המילה נשמרת בשלמותה ומדווח ממצא מפורש.

**התיקון שנדחף:**
- הסרת קטיעת הכותרות אחרי שתי שורות. עטיפה טבעית בגבולות מילים ממשיכה עד שכל המילים המקוריות מופיעות.
- הסרת הוספת `…` מלאכותית בסוף כותרת.
- החלפת הממצא `title-truncated` בממצא `title-word-wider-than-row` עבור מילה בודדת שאינה יכולה להיכנס ברוחב הזמין, תוך שמירת המילה בשלמותה.
- חישובי גובה הרשומות וחותמת ה-TOC נשארו מקור הגיאומטריה; לא שונו גדלי הגופן, רמות ההיררכיה, ההזחות, ה-leaders, מספרי העמודים או סדר הרשומות.

**מיפוי היררכיית התורה שאומת מול הקוד:**
- רמה 1 = חלק; ממורכזת ובולטת.
- רמה 3 = הלכה; מודגשת, ללא הזחת סימן.
- רמה 2 = סימן; מוזח ב-1em, מספר הגימטריה בלבד מודגש, שם הסימן במשקל גוף.
- המתאם מגדיר `toc-level-2-inline=false` ו-`toc-level-3-inline=false`, ולכן מסלול ה-TOC הקלאסי חל על הרשומות הפשוטות. לא שונתה ההיררכיה הסמנטית.

**מגבלה שעדיין פתוחה:** לא הופק עדיין PDF חדש. לכן לא נטען שמספר עמודי ה-TOC, מיקומי העוגנים או המראה החזותי אומתו לאחר התיקון. רשומה חריגה שגובהה גדול מעמוד שלם עדיין תופיע כאבחון `row-taller-than-page`; אין קטיעה שקטה של הטקסט.

## שלב 2.1 — תיקון regex לאחר בדיקת העטיפה

לאחר דחיפת Stage 2, בדיקת עשן ממוקדת על `wrapTitle()` החזירה שורה אחת ארוכה במקום עטיפה. קריאת המקור הראתה שה-regex נכתב כ-`/\\\\s+/` (שני backslashes בפועל), ולכן לא זיהה whitespace. הוא תוקן ל-`/\\s+/` ב-commit `d43b6672acff8052ba92c497f4ab8c3f95006be5`. לאחר התיקון:
- תחביר `toc-builder.js` עבר.
- בדוגמה בת 15 מילים וברוחב מדידה של 100px התקבלו 10 שורות.
- מספר המילים לפני/אחרי תואם (15/15), לא הייתה קטיעה ולא נוספו ellipsis.
- זו בדיקת פונקציה ממוקדת בלבד; אין בה הוכחה לתוצאת PDF.

## ממצא אנכי נוסף — שורות ריקות אינן בלוקי עימוד

`block-tokenizer.js` מסווג שורה ריקה כ-`kind: 'blank'`; `document-model.js` שומר אותה ב-`source.skeleton` וב-`source.blankLines` לשחזור המקור; `model/roundtrip.js` הוא הצרכן של רשומות אלה לצורך round-trip. לא נמצא מעבר שממיר אותן לבלוקי פסקה בזרימת ה-layout. לכן אין בסיס לייחס להן את הרווחים האנכיים המוגזמים.

ב-`dp-planner.js`, `pushLines()` מחשבת `blockGapPx` רק כאשר `meta.firstOfBlock` אמת, מיישמת אותו רק בשורת הפתיחה של הקריאה, ומדכאת אותו בראש טור/עמוד. ברירת המחדל הפעילה `grid-block-gap-pct=2` מייצרת 20% מגובה השורה (כ-0.272em בשורה 1.36em), פחות מ-`paragraphGapEm=0.48` שבמקור הישן. המיפוי החסר של paragraphGapEm הוא פער parity, אך הוא אינו מסביר רווח גדול; לא הוכח כפל-gap בקוד שנבדק. אין להחיל 0.48em גלובלי בלי מיפוי לפי סוג בלוק.

## שלב 3 — יישור הערות הכותרת העליונה עם המידות הפעילות

נמצאו הערות קוד לא מעודכנות ב-`structural-stamps.js`: הן ציינו מדידה ב-9pt, מידות ייחוס 15/11pt וקו ב-y=82.67. המתאם הפעיל `configToRedSettings()` מעביר 11.5pt לצדדים ו-10.5pt למרכז; המפרט הישן מאשר מידות אלה; `materialize.js` מצייר את הקו ב-55.69bp וה-baseline נקבע ל-56.17bp. תוקנו ההערות בלבד, בלי שינוי גיאומטריה או התנהגות.
ה-config שנבדק משתמש ב-B5 JIS ובשול עליון 2.6cm, כך שהנוסחה הנוכחית ל-baseline מתיישבת עם מדידת הייחוס.

**מה עדיין פתוח:** בניית PDF חדש מהמטמונים והשוואה חזותית ל-PDF הישן; אימות מלא של עמודי TOC/שער/recto-verso; ספירת אבחוני gap fallback בפועל; מיפוי legacy מפורט לכל סוגי הבלוקים האנכיים. אלה אינם מאומתים על ידי קריאת קוד או בדיקת תחביר.

## שלב 4 — מיפוי אנכי לפי תפקיד בלוק

הוטמע פרופיל אנכי ייעודי ל-TorahTypeset ב-settings-registry, red-renderer, pipeline ו-dp-planner. המיפוי הסופי: גוף=config.paragraphGapEm (0.48em default), front=0.52em, prose=0.50em, subhead pre=0.85em, inline tag pre=0.55em, inline-tag-follow=paragraphGapEm מלא, H3 pre=0.50em ו-H3 post=0.35em.

H3 band משתמש באותו top/tail בחישוב הגובה, הקיבולת, רשומת הזנב וה-projection. אחרי H3 מתווסף רק ההפרש עד gap הבלוק הבא. חוזה RED העצמאי נשאר 8px+4px+4px כאשר פרופיל TorahTypeset כבוי.

בדיקות mapper ב-12pt/14pt ותחביר עברו. PDF/PNG לא נבנו ולכן אין מדדי after או אימות חזותי.

## שלב 5 — תיקון גופן קידומת המחבר בשער הראשי

**ממצא סיבתי מוכח מול אטלס השער הישן:**
- עמוד 1 באטלס: קידומת המחבר `בעזר החונן לאדם דעת` היא בגודל 12.95bp, בגופן `FontbitLivorna` רגיל; שם המחבר `אליהו הכהן כץ` בגודל 15.94bp, בגופן `FontbitLivorna-Bold`.
- `configToShaarSpec()` העבירה עד כה `authorFont: 'TorahBold'` גם לשדה קידומת המחבר. `buildShaarBlocks()` השתמשה ב-`fam('authorFont')` לקידומת, ולכן הקידומת נמדדה והוקרנה במשפחת Bold למרות `bold:false`. המשפחה המפורשת היא שקובעת את קובץ הגופן בפועל.
- **תיקון:** הוסף `prefixFont: 'TorahBody'` למפרט השער, והשתמש בו לקידומת; `authorFont: 'TorahBold'` נשאר לשם המחבר. לא שונו baseline (448.12bp/474.30bp), גדלים (13pt/16pt), סדר הבלוקים, המסגרת או העיטורים.

**סטטוס:** תיקון קוד ממוקד. נדרשת בניית PDF ורינדור עמוד 1 כדי לוודא את משקל הגופן בפועל; אין עדיין אישור חזותי.

## תיקון המשך לשלב 4.1 — סמנטיקת `\\addvspace` והזנב של H3

בדיקה של מימוש LaTeX `ltspace.dtx` מראה ש-`\\addvspace` אינו מצטבר עם ה-skip הקודם: כשה-skip החדש גדול, המימוש מסיר את ה-skip הקודם ומציב את החדש. לכן:
- אחרי inline tag, `\\vspace{-0.2em}` (או `-0.15em` ב-pill) ואחריו `torahpar/torahshortpar` עם `\\addvspace{\\paragraphGapEm}` נותנים את רווח הפסקה המלא, לא 0.28/0.33em. המפתח `torah-inline-tag-follow-gap-em` שונה ל-`config.paragraphGapEm` (ברירת מחדל 0.48em).
- `torahhalacha` מוסיף `\\vspace{0.35em}` לאחר הכותרת; ה-band של TorahTypeset משתמש בזנב 0.35em, ואילו פסקת הגוף הבאה מעלה את סך הרווח ל-`paragraphGapEm` באמצעות ההפרש בלבד. top pad של H3 מחושב מ-0.5em לפי גודל הגוף, במקום ערך קבוע 8px.
- `bandTotal`, סף הקיבולת, רשומת הזנב וה-titleTopPad של H3 משתמשים באותה גיאומטריה settings-aware. כאשר הפרופיל כבוי נשאר חוזה RED 8px+4px+4px ללא שינוי.

מקור LaTeX שנקרא: `ltspace.dtx`, `\\@xaddvskip` והגדרת `\\addvspace`; ראה גם <https://latex-project.org/help/documentation/source2e.pdf>.
בדיקת תחביר ובדיקות mapper ל-12pt/14pt יבוצעו לאחר הדחיפה.
## מצב עדכני לאחר commit fbe73fd

- רווחים אופקיים: תיקון source-empty glue ואבחון fallback נמצאים בענף; אין מדידת PDF חדשה.
- רווחים אנכיים: מיפוי per-role ותיקון inline-tag/H3 נדחפו; תחביר ו-mapper smoke עברו; PDF חסר.
- TOC: קטיעת כותרות הוסרה וה-regex תוקן; נבדקו שימור מילים ועוגני classic rows מול האטלס; תוצאה מלאה עדיין דורשת PDF.
- שער: קידומת המחבר הועברה לגופן רגיל לפי אטלס; נדרש render חדש.
- Header: geometry ו-PageModel המשותף נבדקו בקוד; אין שינוי offset ללא ראיה; נדרש render חדש.

**חסם build:** סביבת הריצה כוללת Node v22.16.0, אך אין בה checkout מקומי של הענף. ניסיון `git ls-remote` נכשל ב-`Could not resolve host: github.com`, ולכן לא ניתן למשוך working tree. חיבור GitHub מאפשר קריאה/כתיבה של קובצי repository, אך אינו מספק כאן סביבת checkout להרצת `node build.js`. ה-PDF השמור בריפו קודם ל-commits אלה ואינו אימות.
## הבהרה סיבתית — vspace אחרי subhead

במקור `torahsubhead` (centered_bold הפעיל) מסיים ב-`vspace(0.25em)`, אך הפסקה הבאה נוצרת על ידי `formatAnswerParagraph()` כ-`torahpar` או `torahshortpar`, וכל אחת מתחילה ב-`addvspace(paragraphGapEm)`. `addvspace` מחליף את ה-skip הקודם כאשר החדש גדול ממנו. לכן gap הגוף הסופי הוא 0.48em; אם הבלוק הבא הוא subhead, ה-0.85em pre-gap שלו מחליף את ה-0.25em. ה-DP משתמש ב-gap של הבלוק הבא ולכן אינו דורש מפתח subhead-follow נפרד. לא נוספה גיאומטריה כפולה. מצב זה תואם ל-`subheadStyle=centered_bold` בקובץ config הפעיל.

## תיקון קצה — שמירת paragraphGapEm=0

במתאם TorahTypeset הוסר clamp תחתון מלאכותי של 0.1em משני המיפויים של paragraphGapEm (רווח גוף ורווח אחרי inline tag). כעת 0 נשמר כפי שהוגדר ב-config, בהתאם לטווח המפתח הפנימי (min:0). לא שונה הערך ברירת המחדל 0.48em. הערת registry של H3 עודכנה: פרופיל TorahTypeset משתמש ב-top pad דינמי .5em לפי גודל הגוף; חוזה RED העצמאי נשאר 8px.
