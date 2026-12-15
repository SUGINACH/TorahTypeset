# דו"ח מימוש — תיקון טיפוגרפי ממוקד TorahTypeset 2.0.0RED

תאריך עדכון: 15 בדצמבר 2026  
ענף כתיבה: `2.0.0RED` בלבד  
HEAD קוד שנבדק: `fbe73fd22513cb07f45dd514e6cdce934911fa16`

## 1. סיכום

בוצעו תיקוני קוד ממוקדים בחמישה מוקדים: source glue אופקי, אבחון gap mapping, עטיפת כותרות TOC ללא אובדן, רווחים אנכיים לפי תפקיד בלוק וגופן קידומת המחבר בשער. הערות header/geometry מיושנות תוקנו.

**המצב אינו PASS סופי.** אין PDF חדש לאחר התיקונים, אין מדדי before/after חדשים, ואין ביקורת חזותית של התוצרים. ה-PDF השמור בריפו קודם ל-commits אלה ולכן אינו ראיה לתוצאה החדשה.

## 2. Commits שנדחפו

| תחום | Commit |
|---|---|
| מפריד אופקי ריק + אבחון fallback | `fb79c1b1ce83b63f79d07986d6e157a955800788` |
| עטיפת TOC ללא קטיעה | `67b19aa36515c881fb95cfa4862e0caa4a745b73` |
| תיקון regex של עטיפת TOC | `d43b6672acff8052ba92c497f4ab8c3f95006be5` |
| הערות header/geometry | `f216e0d3f3ac8e261550592a1780f1a538accd51` |
| דו"ח מימוש ראשוני | `3302bc256f0f4a334add8311928e1a5f57deb5ec` |
| מיפוי רווחים אנכיים per-role | `306243102a86256b314abe406cba511cbb485609` |
| גופן רגיל לקידומת המחבר בשער | `5693cfc3d06353fd5f6eae1b6e185626de3cdefb` |
| סמנטיקת addvspace וזנב H3 דינמי | `e772db7a4e8c38d02dca2bf528d81996589a8886` |

הדחיפות נעשו ב-expected SHA וב-force=false. HEAD מרוחק נבדק אחרי כל שלב; הקבצים נקראו בחזרה מ-GitHub.

## 3. תיקוני קוד

### 3.1 רווח אופקי ומיפוי gaps

- `glueItemFor()` ב-`line-items.js` מודדת רוחב אפס כאשר טווחי המקור סמוכים ואין תו מפריד. הזדמנות השבירה נשמרת; NBSP/atomic glue לא שונו.
- `projectLine()` ב-`materialize.js` מקבלת הקשר עמוד/טור/מקטע; fallback natural-space נשמר אך נרשם diagnostic עם tokenId, מספר מילים ו-gaps וסיבת mismatch.
- לא שונו stretch/shrink ratios או רוחב הטורים. עדיין נדרש למדוד את מספר ה-fallbacks בפועל ב-PDF החדש.

### 3.2 תוכן העניינים

- הוסרה מגבלת שתי השורות שגרמה להשמטת מילים ולהוספת ellipsis.
- עטיפה נעשית בגבולות whitespace; מילה בודדת רחבה נשמרת שלמה ומדווחת.
- שגיאת escaping ב-regex שהתגלתה בבדיקת smoke תוקנה ב-commit `d43b667…`.
- היררכיית חלק/הלכה/סימן, גימטריה, labels, leaders ויעדי עמוד לא שונו.
- אטלס pages3–8 הושווה ל-baseline/pitch של classic TOC; pitch של 18.05bp ו-first baselines של 135.33bp (עמוד ראשון) / 83.66bp (המשך) תואמים לקוד. אין בכך אישור לכל רשומות הספר או למסלול הכללי.

### 3.3 רווחים אנכיים — המיפוי הסופי

פרופיל TorahTypeset פנימי הוגדר ב-`settings-registry.js` וממופה ב-`configToRedSettings()`, ללא פקדי UI. כאשר הפרופיל כבוי ברירות המחדל של RED נשארות ללא שינוי.

| סוג | מקור ישן | מימוש בפרופיל |
|---|---:|---|
| גוף (`torahpar`/`torahshortpar`) | `paragraphGapEm`, ברירת מחדל 0.48em | מה-config |
| front matter | 0.52em | 0.52em |
| prose | 0.50em | 0.50em |
| subhead לפני | 0.85em | 0.85em |
| subhead אחרי | 0.25em `vspace` | אינו gap סופי עצמאי: ה-`addvspace` של הבלוק הבא מחליף אותו לפי סוג הבלוק הבא |
| inline tag לפני | 0.55em | 0.55em |
| אחרי inline tag | `vspace` שלילי ואחריו `addvspace(paragraphGapEm)` | `paragraphGapEm` המלא, עקב סמנטיקת `addvspace` |
| H3 לפני | 0.50em | top pad דינמי 0.50em |
| H3 אחרי | 0.35em | tail דינמי 0.35em |

`pipeline.js` מתייג פסקאות body/front/prose/inline-tag-following. `dp-planner.js` משתמש באותה פונקציית gap בהצבה ובהערכת קיבולת/פיצול/הערות/escort. בחוזה H3, אותו top/tail נכנס ל-`bandTotal`, בדיקת קיבולת, רשומת tail ו-`titleTopPadPx`. פסקת הגוף הבאה מוסיפה רק את ההפרש עד 0.48em; H5 מוסיפה רק את ההפרש עד 0.85em. בחוזה RED העצמאי נשארת גיאומטריית 8px+4px+4px.

בדיקות mapper פונקציונליות ב-12pt וב-14pt עברו:
- 12pt: H3 top8px/tail6px; body gap8px; residual2px אחרי H3; H5 pre14px, residual8px אחרי tail.
- 14pt: H3 top9px/tail7px; body gap9px; residual2px אחרי H3; H5 pre16px, residual9px אחרי tail.

**הכרעת מיפוי:** ה-0.25em של `torahsubhead` הוא `vspace` מיידי, אך `formatAnswerParagraph()` מפיק לאחריו פסקת גוף דרך `torahpar`/`torahshortpar`, שכל אחת פותחת ב-`addvspace(paragraphGapEm)`. לפי סמנטיקת `addvspace`, ה-gap החדש הגדול מחליף את הקודם; לכן gap גוף אפקטיבי הוא 0.48em. אם הבלוק הבא הוא subhead נוסף, ה-0.85em pre-gap שלו מחליף את ה-0.25em. ב-`config.json` הפעיל `subheadStyle=centered_bold`; אין צורך במפתח follow נפרד ל-subhead בפרופיל הנוכחי. וריאציות `underlined` (0.30em) ו-`side_accent` (0.28em) גם הן skips קודמים בלבד, וה-gap הבא נקבע לפי הבלוק הבא. מיפוי per-role הנוכחי משיג זאת בלי להוסיף gap כפול.

### 3.4 השער הראשי

- אטלס עמוד1 מראה את קידומת המחבר `בעזר החונן לאדם דעת` ב-FontbitLivorna רגיל, ואת שם המחבר ב-FontbitLivorna-Bold.
- ה-adapter מעביר כעת `prefixFont: TorahBody`; `authorFont: TorahBold` נשאר לשם המחבר.
- חמשת ה-baselines וה-frame ornaments לא שונו. עדיין נדרש PDF כדי לוודא משקל/גודל ויזואליים.

### 3.5 כותרות עליונות

ה-baseline 56.17bp, קו 55.69bp ועובי0.95pt, ו-slot geometry משותף ל-DOM/PDF נבדקו בקוד ובמפרט. תוקנו הערות ישנות בלבד. אין שינוי offset או geometry כי לא נמצאה ראיה לפגם. נדרשת בדיקת עמודי recto/verso בפלט חדש.

### 3.6 יישור דו-צדדי של גוף הטקסט

ה-PDF שהעלה המשתמש (173 עמודים) הראה בעמוד 7 שש שורות פנימיות בפסקה בטור השמאלי ברוחב 147.5–165.6pt מתוך 178pt (ממוצע 89.1%). השורה שאחריה היא סוף הפסקה וממורכזת.

**סיבת השורש:** גוף הפסקאות השתמש במילוי greedy; ההקרנה סימנה justify, אבל ההקצאה נקטעה ב-`0.6×natural space` והשאירה שול שמאלי פתוח. בנוסף, תוספת ragged-end של KP נכללה גם בחישוב חיתוכים פנימיים.

**תיקון commit `c627db5…`:** פסקאות/הערות בפרופיל TorahTypeset עוברות ל-Knuth–Plass; ragged-end נשמר רק לשורה האחרונה; נוסף תקציב חירום פנימי `1.8em` (המקור: `\\emergencystretch=1.8em`); כל יתרת הרוחב של שורה פנימית מחולקת בין glue חיצוני. כותרות שומרות על מדיניות השבירה והיישור שלהן. RED העצמאי שומר על תקרת המתיחה הקודמת.

**שמירת סוף פסקה:** `LineModel.isLast` נקבע לפי השורה האחרונה של בלוק הפסקה, לא לפי שורה תחתונה בטור/עמוד. `lineAlignOf` ממשיכה למרכז את שורת הסיום לפי `centerLastLine=true`.

## 4. בדיקות שבוצעו לאחר הדחיפה

- תחביר `new Function()` עבר לעשרת הקבצים שנבדקו קודם; לאחר מכן ארבעת הקבצים ששונו ליישור גוף הטקסט (`line-model.js`, `kp-linebreak.js`, `settings-registry.js`, `red-renderer.js`) עברו תחביר בנפרד.
- TOC wrap smoke: 15 מילים נשמרו ונעטפו ל-10 שורות בדוגמת מדידה; מילה בודדת רחבה נשמרה ודווחה; כותרת קצרה נותרה בשורה.
- Vertical gap mapper smoke: 12pt ו-14pt, כולל H3 top/tail ו-after-H3 body/subhead; paragraphGapEm=0 נשמר; RED standalone נשמר. Body justification smoke: KP שימר 24/24 מילים וחילק אותן לחמש שורות; רק האחרונה final; הקצאת glue מילאה את רוחב הטור בפרופיל TorahTypeset ולא שינתה את תקרת RED כאשר הפרופיל כבוי.
- `package.json` אינו מגדיר test scripts. לא נמצאו GitHub Actions workflows קיימים.
- לא הורצו suite, CI, layout audit או build מלא.

## 5. PDF ונתוני השוואה — מה ידוע ומה חסר

- Legacy main PDF: 251 עמודים; B5 JIS 515.91×728.50bp; body word gaps median2.82bp, p90 4.29bp, p99 5.71bp, max11.50bp, 0% מעל1em.
- RED saved comparison (pre-fix): 1,076 עמודים; word-gap median14.17bp, p90 19.97bp, p99 25.61bp, max145.67bp; median page share מעל1em 71.43%. אלה נתונים מתוצר שמור לפני commits אלה, לא מדדי after.
- Build command לפי README: `node build.js --from-caches`. סביבת הריצה כוללת Node v22.16.0 אך אינה כוללת checkout מקומי. ניסיון `git ls-remote` נכשל ב-`Could not resolve host: github.com`; הורדת archive בינארי לא הצליחה. GitHub connector זמין לקריאה/כתיבה טקסטואלית, אך אינו מספק כאן working tree להרצת פקודת Node.
- `book.pdf` הקיים בריפו קודם ל-commits מ-15 בדצמבר, ולכן אינו משמש אימות.
- אין PDF חדש, אין PNG renders, אין overlay, אין metrics after; ראה `FOCUSED_TYPOGRAPHY_PDF_REVIEW_HE.md` ו-`FOCUSED_TYPOGRAPHY_METRICS.csv`.

## 6. החלטת מצב

**PARTIAL / BLOCKED.** תיקוני הקוד הממוקדים נדחפו, כולל מיפוי הרווח שאחרי subhead לפי סמנטיקת `addvspace` של הבלוק הבא. תנאי הקבלה הסופיים עדיין לא הושגו משום שאין build חדש, PDF, מדדי after או השוואה חזותית. אין למזג לענפים אחרים ואין להכריז על השלמה.

## תיקון קצה — שמירת paragraphGapEm=0

במתאם TorahTypeset הוסר clamp תחתון מלאכותי של 0.1em משני המיפויים של paragraphGapEm (רווח גוף ורווח אחרי inline tag). כעת 0 נשמר כפי שהוגדר ב-config, בהתאם לטווח המפתח הפנימי (min:0). לא שונה הערך ברירת המחדל 0.48em. הערת registry של H3 עודכנה: פרופיל TorahTypeset משתמש ב-top pad דינמי .5em לפי גודל הגוף; חוזה RED העצמאי נשאר 8px.

### 3.7 תיקון חוזר: מניעת שורה חד-מילתית והגבלת קיבולת היישור

ב-PDF החדש שהעלה המשתמש (75 עמודים) נמצאה בעמוד 7 המילה `שימצא` לבדה בשורת ביניים, ברוחב 26.7pt מתוך 177.88pt. בבדיקה התגלו שתי טעויות בתיקון הקודם `c627db5`: KP העניק לשורה פנימית ללא glue יחס מתיחה 0/badness 0, וה-LineModel חילק את כל יתרת הרוחב ללא תקרת capacity. לכן המרווחים עלולים היו להתרחב מעבר למידה.

**תיקון commit `194f4a4`:**
- חיתוך פנימי ללא glue חיצוני נפסל אם נשאר רוחב ריק גדול מ-`FIT_EPS`; שורת מילה אחת מותרת רק בסוף פסקה אמיתי או כשהמילה ממלאת כמעט את כל הטור.
- מתיחת כל שורה מוגבלת לסכום stretch שנמדד ב-glue ועוד תקציב חירום אחד של 1.8em, מחולק לפי משקל הרווחים.
- לכל glue נשמרים `stretchCapacityPx` ו-`emergencyStretchPx`; ההקצאה משתמשת בערך רציף שאינו חורג מה-capacity של אותו gap.
- אם נשאר overflow, נשמר `justificationOverflowPx` ונרשם diagnostic `justify-capacity-exhausted`. אין מתיחה בלתי מוגבלת ואין fallback שקט שמעמיד פנים שהשורה מלאה.
- המדיניות של כותרות, פרופיל RED העצמאי ויישור שורת הסיום לא השתנו.

**Smoke ממוקד:** רוחבי 25 המילים של הפסקה מעמוד 7 הוזנו ל-KP. התקבלה חלוקה 7/7/7/4, כל המילים נשמרו וללא שורה פנימית חד-מילית. נבדקה גם שורת final חד-מילית, ונשמרה כמותרת. בדיקת ההקצאה הוכיחה שה-glue החיצוני נשאר בתוך הקיבולת, internal glue נשאר קשיח, ושורת סיום אינה נמתחת.

ה-PDF שהועלה נוצר לפני commit זה. אין עדיין build/PDF חדש אחרי `194f4a4`, ולכן התיקון מאומת בקוד וב-smoke בלבד, לא חזותית.
### 3.8 תיקון שורש נוסף — יישור גוף ורווחים חריגים ב-`book(2).pdf`

**ה-PDF שהועלה כעת:** 71 עמודים, B5 בגודל 515.90×728.51pt. במטא-דאטה לא נמצאו creationDate, creator או מזהה build; אי אפשר לקשור אותו ל-SHA מסוים.

**מדידה גיאומטרית רחבה (לא גוף טהור):** 3,652 קבוצות שורה מועמדות על פני כל העמודים, לאחר קיבוץ baseline ופיצול לשני חצאי העמוד, סינון של לפחות 4 מילים ורוחב דיו 55pt ומעלה. חציון gap בין מילים 10.083pt, p90=13.224pt, p95=13.923pt, p99=15.840pt, מקסימום19.320pt. חציון רוחב הדיו 88.59% מרוחב טור הייחוס. בעמוד6: 41 קבוצות, חציון gap10.512pt וחציון ink-fill89.15%. המדגם כולל גם הפניות/כותרות/הערות, ולכן הוא מאשר בעיה רחבה בפלט אך אינו מדד body-only.

**ממצא היישור:** `lineAlignOf()` כבר מיישר `justify` כל שורה שאינה `isLast`. `isLast` נקבע רק לשורה האחרונה של הפסקה אחרי הרכבת כל שורותיה, ו-`pushLines()` מעתיק את רשומת השורה בשלמותה גם במעבר טור/עמוד. לכן סוף טור או עמוד באמצע פסקה אינו אמור להפוך את השורה האחרונה שם לשורה אחרונה של הפסקה. לא שיניתי את חוזה `isLast`.

**ממצא סיבתי של הרווחים:** הבעיה הייתה בתקציב `emergencystretch=1.8em`: הוא הועבר למעבר KP הרגיל וגם נוסף ל-capacity הפיזי של רווחי המילים, כך שגם שורות שלא נזקקו לסבב חירום יכלו לקבל הרחבה עודפת.

**תיקוני הקוד שנדחפו:**
- `c34ceb8c` — KP מבצע תחילה ניסיון רגיל ללא emergency stretch. רק אם אין מסלול שבירה שלם, הוא מריץ ניסיון חירום נוסף עם תקציב 1.8em. במעבר רגיל אין emergency allocation.
- `293daad8` — שורות שנבחרו במעבר החירום מסומנות `emergencyPass:true`. רק שורות אלה מקבלות את ההרחבה הנוספת על גבי ה-glue הקיים, פרופורציונלית ליכולת המתיחה הנמדדת של כל gap. אין יצירת glue חדש או מתיחה בלתי מוגבלת.
- `a6c32fb1` — נוסח ה-diagnostic עודכן כדי לשקף במדויק שהרחבת ה-glue חלה רק על שורות שסומנו `emergencyPass`.

אם גם המעבר הרגיל וגם מעבר החירום אינם מוצאים מסלול, נשאר fallback מסומן ו-diagnostic. אם קיבולת השורה עדיין אינה מספיקה, `justify-capacity-exhausted` נשאר גלוי במקום להסתיר חריגה.

**Smoke אחרי הדחיפה:**
- תחביר `kp-linebreak.js` ו-`line-model.js` עבר.
- בדיקת wrapper הראתה שפתרון רגיל מריץ pass יחיד עם emergency=0; רק כשל של pass רגיל מפעיל pass שני עם 28.8px ב-12pt.
- בדיקת allocation הראתה שאין emergency capacity בשורות רגילות; הוא מוסף רק ל-cut המסומן emergencyPass.
- בדיקת `lineAlignOf()` החזירה justify לשורה פנימית (גם כשהיא משמשת המשך טור/עמוד), center רק לשורה האחרונה האמיתית לפי config, ו-center לכותרות.

**מה עדיין חסר:** לא הורץ build חדש מה-HEAD הנוכחי ולא הופק PDF אחרי commits אלה. המדדים של `book(2).pdf` הם מדדי הקלט שהמשתמש העלה, לא מדדי after.