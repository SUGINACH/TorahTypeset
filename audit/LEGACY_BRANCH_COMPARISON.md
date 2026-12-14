# השוואת הענפים: `main`, `2` ו-`2.0.0RED` — מה יש בכל ענף ומה עבר למנוע החדש

מסמך זה עונה על שאלה אחת: מהו הכלי הישן שיש לשחזר, ומה בו באמת עבר אל `2.0.0RED`. כל הטבלאות שבנספחים נוצרו באופן מכני מתוך אובייקטי git ומתוך קובצי המקור; הניתוח שלהלן מסיק מהן בלבד.

## 1. שלושה דורות של אותו כלי

`main`, `2` ו-`2.0.0RED` אינם שלושה כלים שונים אלא שלושה מצבים של כלי אחד: סקריפט `build.js` שקורא קבצי DOCX, מסייג אותם, מגהה באמצעות AI, מתרגם את התוכן ל-LaTeX ומהדר אותו ב-LuaLaTeX לספר; לצדו ממשק מקומי (`index.html` ו-`ui-server.js`) וקובץ תצורה.

| מאפיין | `main` | `2` | `2.0.0RED` |
|---|---|---|---|
| פונקציות ב-`build.js` | 47 | 26 | 35 |
| פונקציות עימוד ה-LaTeX | 8 | 0 | 0 (הוסרו) |
| מפתחות בתצורה | 73 | 24 | 73 |
| `index.html` | 144,981 בתים | 45,241 בתים | זהה ל-`main` |
| גופנים במאגר | 6 | 2 | 6 |
| קבצי DOCX | 0 | 0 | 528 |
| `book.tex` | 1,145,077 בתים | 54,326 בתים | אין |
| `book.pdf` | 251 עמודים | 14 עמודים | 1,076 עמודים |
| מנוע עימוד משלו | — | — | 119 קבצי `red-engine/` + `red-renderer.js` |

**`2` הוא הדור הקודם.** יש בו פחות: 26 פונקציות לעומת 47, 24 מפתחות תצורה לעומת 73, שני גופנים בלבד, ואין לו את פונקציות בניית עמוד השער, כותרת הסימן, הקישוט והכותרת העליונה. הפונקציה היחידה שקיימת בו ולא ב-`main` היא `findLocalLua`. המטמונים שלו הם תת-קבוצה מדויקת של המטמונים של `main` (134 רשומות מתוך 134). לכן הענף `2` אינו מקור להתנהגות שאינה קיימת ב-`main`, והבסיס לשחזור הוא `main`.

**`2.0.0RED` שומר את המעטפת ומחליף את הליבה.** קובץ התצורה, שדות הממשק ו-`ui-server.js` זהים ל-`main`. לעומת זאת, 13 פונקציות שבנו את קדם-המסמך, את עמוד השער, את כותרת הסימן, את הקישוט ואת הכותרת העליונה הוסרו מ-`build.js`, ואת מקומן תפסו מתאם שמתרגם שורות LaTeX לשורות של המנוע החדש. כלומר, התוכן עדיין עובר דרך הכלי הישן עד שלב יצירת השורות, אך העימוד — חלוקת השורות, הטורים, העמודים והקישוט — נעשה במנוע אחר.

## 2. מה עובר למנוע החדש ומה לא

מאקרו-יסוד (`audit/LEGACY_MACRO_INVENTORY.csv`, 186 שורות) עוקב אחר כל פקודה שבה משתמש גוף `main/book.tex`, ורושם מה עשה איתה המתאם של RED. שלוש קבוצות עולות ממנו:

**מה שתורגם לשורה בעלת משמעות במנוע החדש.** `\torahpar` הפך לשורת גוף עם "חלון" של מילת פתיחה; `\torahsubhead` לכותרת מדרגה 5; `\simanheader` לכותרת מדרגה 2 שכוללת את השאלה; `\torahhalacha` לכותרת מדרגה 3; `\torahsidemark` להערת שול.

**מה שהומר בלי שקילול של המקור.** `\tparen` (1,799 הופעות), שבספר הישן מדפיס סוגריים בגודל 10.2pt, תורגם לטקסט רגיל, בלי טווח גודל נפרד. `\hspace` ו-`\vspace` (954 ו-569 הופעות) הושמטו. `\torahornament` הפך לקישוט וקטורי שמצויר אחרי העימוד, בלי שנשמר לו מקום.

**מה שלא מומפו כלל.** `\setHalachaTab` (37 הופעות) אין לו מיפוי; `\rule` ו-`\color` מסומנים כ"לא ממופים במתאם". 151 פקודות נוספות (בעיקר פקודות ליבה של LaTeX כמו `\par`, `\noindent` ו-`\centering`) סומנו כ"לבדיקה בשלב 4".

## 3. התצורה: 73 מפתחות, ולא כולם פועלים

ב-`main` יש 73 מפתחות תצורה, והם זהים בשלושה מקומות: ברירת המחדל ב-`build.js`, קובץ `config.json`, ושדות `cfg…` בממשק. ב-`2.0.0RED` אותם 73 מפתחות עדיין קיימים בשלושת המקומות, אך מעבר ראשון מצא: 49 מפתחות ממופים במתאם, 15 אינם נקראים כלל במתאם, ו-9 נוגעים רק לשלב הבנייה (סיווג והגהה). בין 15 המפתחות שאינם נקראים: `paragraphGapEm`, `windowLines`, `openerBold`, `keepQuestionWithAnswer`, `subheadStyle`, `edgeTabs`, `edgeTabShade`, `inlineTagStyle`, `columnRuleWidthPt`, `footnoteRuleAlign`, `tocColumns`, `indexColumns`, `pageNote`, `showPageNote`. משמעות הדבר: משתמש שמשנה אחד מהם בממשק עשוי שלא לראות כל שינוי בספר.

## 4. שני מצבי תוכן, לא אחד

`book.tex` של `main` נבנה מ-138 סימנים, 35 הלכות וחלק אחד. ה-DOCX של סימנים אלה אינם במאגר. לעומת זאת, ב-`2.0.0RED` יש 528 קובצי DOCX, שרק חלקם מופיעים בתוכנית הספר הישנה (412 ב-`book-plan.json` ו-218 ב-`proofread-cache.json`), ו-116 מהם אינם מופיעים בה כלל. דוח ה-QA של RED מתאר ספר שנבנה מ-353 קבצים, לפני שקובצי ה-DOCX נוספו לענף. אין, אם כן, קורפוס אחד שממנו נבנו שני הספרים.

## 5. מה אומרים דוחות ה-QA

| שדה | `main` | `2.0.0RED` |
|---|---|---|
| סימנים | 138 | 353 |
| עמודים | 251 | 1,076 |
| עמודים לסימן | 1.82 | 3.05 |
| שורות דלילות | 120 | 0 |
| `contentPreserved` | שדה חסר | `false` |
| `status` | `warnings` | `clean` |

שני הבדלים טעונים הסבר, והם נחקרים בהמשך: מדוע ספר RED ארוך כמעט פי-1.7 לסימן, ומדוע הוא מוגדר `clean` בה בשעה ששימור התוכן שלו מוגדר `false`.

## 6. מסקנות לתוכנית העבודה

1. הבסיס לשחזור הוא `main` בלבד; הענף `2` אינו מוסיף התנהגות.
2. המנוע החדש אינו "אותו עימוד במנוע אחר": הוא מתרגם את פלט הכלי הישן שורה-שורה ומעמיד עימוד משלו. לכן יש להגדיר בנפרד מהו עימוד תקין, ולמדוד את המנוע החדש כנגד הגדרה זו.
3. 15 מפתחות תצורה הם כיום ללא השפעה; הם יקבלו סטטוס מפורש (מיושם / חלקי / חסר / לא רלוונטי) בשלב 5.
4. ההבדל בין שני מצבי התוכן יתועד ככשל עצמאי, כדי שהשוואת העימוד לא תערבב בין הבדלי תוכן להבדלי עימוד.

---

## נספח א — טבלאות שנוצרו באופן מכני (`audit/stage1_tables.md`)

### עצי קבצים — השוואה בין ענפים (ללא פירוט עצי ספקיים)

| זוג ענפים | תפקיד | נוספו | הוסרו | שונו | זהים |
|---|---|---|---|---|---|
| `main` → `2` | added | 0 | 0 | 0 | — |
| `main` → `2` | generated-latex | 0 | 0 | 1 | — |
| `main` → `2` | generated-pdf | 0 | 0 | 1 | — |
| `main` → `2` | legacy-build-script | 0 | 0 | 1 | — |
| `main` → `2` | modified | 0 | 0 | 0 | — |
| `main` → `2` | red-engine | 0 | 0 | 0 | — |
| `main` → `2` | removed | 0 | 0 | 0 | — |
| `main` → `2` | source-docx | 0 | 0 | 0 | — |
| `main` → `2.0.0RED` | added | 0 | 0 | 0 | — |
| `main` → `2.0.0RED` | generated-latex | 0 | 1 | 0 | — |
| `main` → `2.0.0RED` | generated-pdf | 0 | 0 | 1 | — |
| `main` → `2.0.0RED` | legacy-build-script | 0 | 0 | 1 | — |
| `main` → `2.0.0RED` | modified | 0 | 0 | 0 | — |
| `main` → `2.0.0RED` | red-engine | 119 | 0 | 0 | — |
| `main` → `2.0.0RED` | removed | 0 | 0 | 0 | — |
| `main` → `2.0.0RED` | source-docx | 529 | 0 | 0 | — |
| `2` → `2.0.0RED` | added | 0 | 0 | 0 | — |
| `2` → `2.0.0RED` | generated-latex | 0 | 1 | 0 | — |
| `2` → `2.0.0RED` | generated-pdf | 0 | 0 | 1 | — |
| `2` → `2.0.0RED` | legacy-build-script | 0 | 0 | 1 | — |
| `2` → `2.0.0RED` | modified | 0 | 0 | 0 | — |
| `2` → `2.0.0RED` | red-engine | 119 | 0 | 0 | — |
| `2` → `2.0.0RED` | removed | 0 | 0 | 0 | — |
| `2` → `2.0.0RED` | source-docx | 529 | 0 | 0 | — |

**קבצים בלי ספקי צד שהשתנו בין `main` ל-`2.0.0RED` (קבצי `input_docx/` מסוכמים; הרשימה המלאה ב-`audit/input-inventory.csv`):**

| מצב | קובץ | תפקיד |
|---|---|---|
| added | `TORAH_TYPESET_2_0_0RED_RECOVERY_PLAN_HE.md` | plan-document |
| added | `red-engine/assets/asset-resolver.js` | red-engine |
| added | `red-engine/assets/document-image-admission.js` | red-engine |
| added | `red-engine/assets/hash256.js` | red-engine |
| added | `red-engine/assets/image-meta.js` | red-engine |
| added | `red-engine/audit/editing-recommendations.js` | red-engine |
| added | `red-engine/audit/sparse-lines.js` | red-engine |
| added | `red-engine/audit/stage-snapshots.js` | red-engine |
| added | `red-engine/audit/text-edits.js` | red-engine |
| added | `red-engine/core/canonical-hash.js` | red-engine |
| added | `red-engine/core/events.js` | red-engine |
| added | `red-engine/core/gematria.js` | red-engine |
| added | `red-engine/core/h3-contract.js` | red-engine |
| added | `red-engine/core/imud-geometry.js` | red-engine |
| added | `red-engine/core/ledger.js` | red-engine |
| added | `red-engine/core/legacy-settings-map.js` | red-engine |
| added | `red-engine/core/materialize.js` | red-engine |
| added | `red-engine/core/measure-registry.js` | red-engine |
| added | `red-engine/core/page-model.js` | red-engine |
| added | `red-engine/core/pipeline.js` | red-engine |
| added | `red-engine/core/pua-text.js` | red-engine |
| added | `red-engine/core/settings-registry.js` | red-engine |
| added | `red-engine/decoration/asset-registry.js` | red-engine |
| added | `red-engine/decoration/assets-import.js` | red-engine |
| added | `red-engine/decoration/custom-pages.js` | red-engine |
| added | `red-engine/decoration/dividers.js` | red-engine |
| added | `red-engine/decoration/folio.js` | red-engine |
| added | `red-engine/decoration/gate-design.js` | red-engine |
| added | `red-engine/decoration/headers-builder.js` | red-engine |
| added | `red-engine/decoration/numbering-audit.js` | red-engine |
| added | `red-engine/decoration/ornament-fit.js` | red-engine |
| added | `red-engine/decoration/ornament-ink.js` | red-engine |
| added | `red-engine/decoration/ornament-plan.js` | red-engine |
| added | `red-engine/decoration/page-decorations.js` | red-engine |
| added | `red-engine/decoration/shaar-boxes.js` | red-engine |
| added | `red-engine/decoration/shaar-pages.js` | red-engine |
| added | `red-engine/decoration/svg-sanitize.js` | red-engine |
| added | `red-engine/decoration/theme-sets.js` | red-engine |
| added | `red-engine/decoration/toc-builder.js` | red-engine |
| added | `red-engine/extensions/apply-styles.js` | red-engine |
| added | `red-engine/extensions/extensions-io.js` | red-engine |
| added | `red-engine/extensions/style-schema.js` | red-engine |
| added | `red-engine/import/docx-import.js` | red-engine |
| added | `red-engine/import/xml-lite.js` | red-engine |
| added | `red-engine/import/zip-reader.js` | red-engine |
| added | `red-engine/layout/balancing.js` | red-engine |
| added | `red-engine/layout/candidate-generator.js` | red-engine |
| added | `red-engine/layout/column-flow.js` | red-engine |
| added | `red-engine/layout/constraint-matrix.js` | red-engine |
| added | `red-engine/layout/decision-trace.js` | red-engine |
| added | `red-engine/layout/dp-planner.js` | red-engine |
| added | `red-engine/layout/endnote-pages.js` | red-engine |
| added | `red-engine/layout/footnote-budget.js` | red-engine |
| added | `red-engine/layout/footnote-lanes.js` | red-engine |
| added | `red-engine/layout/furniture-geometry.js` | red-engine |
| added | `red-engine/layout/headings-escort.js` | red-engine |
| added | `red-engine/layout/notes-model.js` | red-engine |
| added | `red-engine/layout/ordering.js` | red-engine |
| added | `red-engine/layout/page-items.js` | red-engine |
| added | `red-engine/layout/page-templates.js` | red-engine |
| added | `red-engine/layout/plan-model.js` | red-engine |
| added | `red-engine/layout/protections-matrix.js` | red-engine |
| added | `red-engine/layout/retreat-loop.js` | red-engine |
| added | `red-engine/layout/side-notes.js` | red-engine |
| added | `red-engine/layout/structural-stamps.js` | red-engine |
| added | `red-engine/line/breaks.js` | red-engine |
| added | `red-engine/line/line-items.js` | red-engine |
| added | `red-engine/line/line-model.js` | red-engine |
| added | `red-engine/line/pipeline-bridge.js` | red-engine |
| added | `red-engine/measure/measure-model.js` | red-engine |
| added | `red-engine/model/adapter.js` | red-engine |
| added | `red-engine/model/document-model.js` | red-engine |
| added | `red-engine/model/identity.js` | red-engine |
| added | `red-engine/model/kinds.js` | red-engine |
| added | `red-engine/model/registry.js` | red-engine |
| added | `red-engine/model/roundtrip.js` | red-engine |
| added | `red-engine/model/source-range.js` | red-engine |
| added | `red-engine/model/validate.js` | red-engine |
| added | `red-engine/notes/markers.js` | red-engine |
| added | `red-engine/output/document-image-raster.js` | red-engine |
| added | `red-engine/output/dom-renderer.js` | red-engine |
| added | `red-engine/output/export-api-legacy.js` | red-engine |
| added | `red-engine/output/export-api.js` | red-engine |
| added | `red-engine/output/geometry-projector.js` | red-engine |
| added | `red-engine/output/html-export.js` | red-engine |
| added | `red-engine/output/line-font.js` | red-engine |
| added | `red-engine/output/pagemodel-dom-renderer.js` | red-engine |
| added | `red-engine/output/pdf-mark-policy.js` | red-engine |
| added | `red-engine/output/pdf-writer.js` | red-engine |
| added | `red-engine/output/project-io.js` | red-engine |
| added | `red-engine/output/shaar-content.js` | red-engine |
| added | `red-engine/output/svg-raster.js` | red-engine |
| added | `red-engine/output/zip-writer.js` | red-engine |
| added | `red-engine/parser/block-tokenizer.js` | red-engine |
| added | `red-engine/parser/bracket-scanner.js` | red-engine |
| added | `red-engine/parser/dfa-lexer.js` | red-engine |
| added | `red-engine/parser/inline-content.js` | red-engine |
| added | `red-engine/typography/dropword.js` | red-engine |
| added | `red-engine/typography/font-keys.js` | red-engine |
| added | `red-engine/typography/font-metrics.js` | red-engine |
| added | `red-engine/typography/font-resolution.js` | red-engine |
| added | `red-engine/typography/font-resolver.js` | red-engine |
| added | `red-engine/typography/font-subset.js` | red-engine |
| added | `red-engine/typography/glyph-outlines.js` | red-engine |
| added | `red-engine/typography/glyph-paint-order.js` | red-engine |
| added | `red-engine/typography/harfbuzz-shaper.js` | red-engine |
| added | `red-engine/typography/kp-linebreak.js` | red-engine |
| added | `red-engine/typography/line-shaping.js` | red-engine |
| added | `red-engine/typography/measure-api.js` | red-engine |
| added | `red-engine/typography/measure-table.js` | red-engine |
| added | `red-engine/typography/note-marker-style.js` | red-engine |
| added | `red-engine/typography/production-typography-runtime.js` | red-engine |
| added | `red-engine/typography/protectors.js` | red-engine |
| added | `red-engine/typography/run-glyph-index.js` | red-engine |
| added | `red-engine/typography/shape-memo.js` | red-engine |
| added | `red-engine/typography/shaped-run.js` | red-engine |
| added | `red-engine/typography/shaping-provider.js` | red-engine |
| added | `red-engine/typography/text-item-shaping-plan.js` | red-engine |
| added | `red-engine/typography/unicode18-bidi-runtime.js` | red-engine |
| added | `red-engine/typography/units.js` | red-engine |
| added | `red-renderer.js` | red-adapter |
| added | `input_docx/` (529 קבצים) | source-docx |
| removed | `book.tex` | generated-latex |
| removed | `‏‏book.tex.TXT` | other |
| modified | `README.md` | readme |
| modified | `book.pdf` | generated-pdf |
| modified | `build.js` | legacy-build-script |
| modified | `package.json` | npm-manifest |
| modified | `qa-report.json` | qa-report |

**קבצים בלי ספקי צד שהשתנו בין `main` ל-`2`:**

| מצב | קובץ | תפקיד |
|---|---|---|
| added | `fonts/desktop.ini` | font |
| removed | `app.ico` | asset |
| removed | `build.js.bak` | legacy-build-backup |
| removed | `build.js.bak2` | legacy-build-backup |
| removed | `build.js.bak3` | legacy-build-backup |
| removed | `build.js.bak4` | legacy-build-backup |
| removed | `build.js.bak5` | legacy-build-backup |
| removed | `build.js.bak6` | legacy-build-backup |
| removed | `config.personal.bak.json` | user-config |
| removed | `fonts/FbwLivorna (1).otf` | font |
| removed | `fonts/FbwLivornaBold (1).otf` | font |
| removed | `fonts/FrankRuhlLibre-Bold.ttf` | font |
| removed | `fonts/FrankRuhlLibre-Regular.ttf` | font |
| removed | `index.html.bak3` | local-ui |
| removed | `index.html.bak4` | local-ui |
| removed | `open-app.vbs` | launcher |
| removed | `qa-report.json` | qa-report |
| removed | `section-notes-cache.json` | cache |
| removed | `start-silent.vbs` | launcher |
| removed | `style-profiles.json` | style-profiles |
| removed | `‏‏book.tex.TXT` | other |
| modified | `book-plan.json` | book-plan |
| modified | `book.pdf` | generated-pdf |
| modified | `book.tex` | generated-latex |
| modified | `build.js` | legacy-build-script |
| modified | `config.json` | user-config |
| modified | `index.html` | local-ui |
| modified | `package.json` | npm-manifest |
| modified | `proofread-cache.json` | cache |
| modified | `ui-server.js` | local-ui-server |
| modified | `הפעל_תוכנה.bat` | launcher |

### פונקציות ב-`build.js` לפי ענף

- פונקציות ב-`main`: 47; ב-`2`: 26; ב-`2.0.0RED`: 35.
- ב-`main` ולא ב-`2` (22): `buildHeaderFooterLatex`, `buildOrnamentCommand`, `buildSimanHeaderMacro`, `buildSingleFontSpec`, `buildTitlePageLatex`, `detectDocTypeFromName`, `extractFrontMatterDoc`, `formatFrontParagraph`, `generateSectionNotesOffline`, `generateSectionNotesWithGemini`, `getActivePageDimensions`, `getAuthorStyleGuidance`, `getTabLayoutMetrics`, `hasCorruptHebrewText`, `hasCorruptPlanEntry`, `maskLongQuotes`, `restoreAndValidate`, `sanitizeHebrewMetadata`, `sanitizePlanEntry`, `sanitizeSideNote`, `shortenTabLabel`, `summarizeDiff`
- ב-`2` ולא ב-`main` (1): `findLocalLua`
- הוסרו במעבר `main` → `2.0.0RED` (13): `buildFontSpecCommand`, `buildHeaderFooterLatex`, `buildLatexPreamble`, `buildOrnamentCommand`, `buildSimanHeaderMacro`, `buildSingleFontSpec`, `buildTitlePageLatex`, `formatAnswerParagraph`, `formatFrontParagraph`, `getActivePageDimensions`, `getTabLayoutMetrics`, `sanitizeSideNote`, `splitFirstWordLatex`
- נוספו ב-`2.0.0RED` (1): `plan_allHasShut`
- פונקציות העימוד (LaTeX) ב-`main/build.js`: 8: `buildFontSpecCommand`, `buildHeaderFooterLatex`, `buildLatexPreamble`, `buildOrnamentCommand`, `buildSimanHeaderMacro`, `buildSingleFontSpec`, `buildTitlePageLatex`, `main`

### תצורה — ספירות מפתחות

| מקור | מספר מפתחות |
|---|---|
| `DEFAULT_CONFIG` ב-`main/build.js` | 73 |
| `DEFAULT_CONFIG` ב-`2/build.js` | 24 |
| `DEFAULT_CONFIG` ב-`2.0.0RED/build.js` | 73 |
| `main/config.json` | 73 |
| `2/config.json` | 25 |
| `2.0.0RED/config.json` | 73 |
| שדות `cfg…` ב-`index.html` (זהה ב-`main` וב-`2.0.0RED`) | 73 |
| `2/index.html` — שדות `cfg…` | 21 |
| מפתחות בפרופיל `personal_meat_tzori` (style-profiles.json) | 66 |
| מפתחות מאוחדים בקטלוג | 73 |

מצב מעבר ראשון (מכני): adapter-mapped: 49, unreferenced-in-red: 15, build-only: 9

### מפתחות עימוד מהקוד הישן שאינם נקראים כלל במתאם RED (מעבר ראשון)

| מפתח | ברירת מחדל ב-main | ערך ב-config של main | פונקציות ב-main/build.js | נקרא ב-build.js של RED |
|---|---|---|---|---|
| `bookPreset` | shut_cm | shut_cm | classifyWithGemini:1;getAuthorStyleGuidance:1;main:1 | 3 |
| `paragraphGapEm` | 0.48 | 0.48 | buildLatexPreamble:1 | 0 |
| `windowLines` | 2 | 2 | buildLatexPreamble:1 | 0 |
| `openerBold` | true | true | buildLatexPreamble:1 | 0 |
| `keepQuestionWithAnswer` | true | true | buildSimanHeaderMacro:1;buildLatexPreamble:1 | 0 |
| `subheadStyle` | centered_bold | centered_bold | buildLatexPreamble:1 | 0 |
| `edgeTabs` | true | false | buildLatexPreamble:1 | 0 |
| `edgeTabShade` | 62 | 62 | buildLatexPreamble:1 | 0 |
| `inlineTagStyle` | bar | bar | buildLatexPreamble:1 | 0 |
| `columnRuleWidthPt` | 0 | 0 | buildLatexPreamble:1 | 0 |
| `footnoteRuleAlign` | right | right | buildLatexPreamble:1 | 0 |
| `tocColumns` | 1 | 1 | main:1 | 0 |
| `indexColumns` | 2 | 2 | main:1 | 0 |
| `pageNote` |  |  | buildLatexPreamble:1 | 0 |
| `showPageNote` | true | true | buildLatexPreamble:1 | 0 |
| `autoProofread` | true | true | proofreadWithGemini:1;main:1 | 2 |
| `geminiApiKey` |  | <מוסתר: ערך לא ריק> | classifyWithGemini:1;proofreadWithGemini:1;generateSectionNotesWithGemini:1;callGeminiGenerateContent:1;main:1 | 5 |

### קבצים ותצורות — טבלת מקור (תקציר)

| קובץ | main | 2 | 2.0.0RED |
|---|---|---|---|
| `build.js` | 118,383 B | 57,721 B | 75,998 B |
| `build.js.bak` | 57,571 B | — | 57,571 B |
| `build.js.bak2` | 58,473 B | — | 58,473 B |
| `build.js.bak3` | 64,109 B | — | 64,109 B |
| `build.js.bak4` | 69,996 B | — | 69,996 B |
| `build.js.bak5` | 74,290 B | — | 74,290 B |
| `build.js.bak6` | 77,286 B | — | 77,286 B |
| `config.json` | 2,283 B | 883 B | 2,283 B |
| `config.personal.bak.json` | 1,006 B | — | 1,006 B |
| `index.html` | 144,981 B | 45,241 B | 144,981 B |
| `index.html.bak3` | 48,395 B | — | 48,395 B |
| `index.html.bak4` | 54,799 B | — | 54,799 B |
| `ui-server.js` | 27,370 B | 15,407 B | 27,370 B |
| `book.tex` | 1,145,077 B | 54,326 B | — |
| `‏‏book.tex.TXT` | 17,012 B | — | — |
| `book.pdf` | 1,592,065 B | 85,803 B | 18,337,155 B |
| `book-plan.json` | 296,796 B | 51,290 B | 296,796 B |
| `proofread-cache.json` | 6,098,403 B | 1,925,027 B | 6,098,403 B |
| `section-notes-cache.json` | 296,936 B | — | 296,936 B |
| `style-profiles.json` | 2,891 B | — | 2,891 B |
| `qa-report.json` | 3,056 B | — | 728 B |
| `package.json` | 256 B | 461 B | 256 B |
| `package-lock.json` | 32,198 B | 32,198 B | 32,198 B |
| `README.md` | 14 B | 14 B | 4,080 B |
| `red-renderer.js` | — | — | 45,313 B |
| `1.png` | 1,457,022 B | 1,457,022 B | 1,457,022 B |
| `app.ico` | 90,814 B | — | 90,814 B |
| `open-app.vbs` | 183 B | — | 183 B |
| `start-silent.vbs` | 192 B | — | 192 B |
| `הפעל_תוכנה.bat` | 87 B | 102 B | 87 B |
| `TORAH_TYPESET_2_0_0RED_RECOVERY_PLAN_HE.md` | — | — | 72,741 B |
| `fonts/FbwLivorna (1).otf` | 109,632 B | — | 109,632 B |
| `fonts/FbwLivornaBold (1).otf` | 108,864 B | — | 108,864 B |
| `fonts/FrankRuhlLibre-Bold.ttf` | 70,904 B | — | 70,904 B |
| `fonts/FrankRuhlLibre-Regular.ttf` | 70,828 B | — | 70,828 B |
| `fonts/LivornaBold.ttf` | 38,760 B | 38,760 B | 38,760 B |
| `fonts/LivornaRegular.ttf` | 39,224 B | 39,224 B | 39,224 B |
| `fonts/desktop.ini` | — | 97 B | — |

### גופנים (שמות פנימיים מטבלאות הגופן)

| קובץ | family (nameID 1 / 16) | subfamily | סוג קווי מתאר | גליפים | unitsPerEm | SHA-256 (12 ראשונות) |
|---|---|---|---|---|---|---|
| `fonts/FbwLivorna (1).otf` | FontbitLivorna /  | Regular /  | TrueType (glyf) | 394 | 2048 | ed309df1c804… |
| `fonts/FbwLivornaBold (1).otf` | FontbitLivorna /  | Bold /  | TrueType (glyf) | 394 | 2048 | 062983d9ed7b… |
| `fonts/FrankRuhlLibre-Bold.ttf` | Frank Ruhl Libre /  | Bold /  | TrueType (glyf) | 602 | 1000 | 066a05f9d5a7… |
| `fonts/FrankRuhlLibre-Regular.ttf` | Frank Ruhl Libre /  | Regular /  | TrueType (glyf) | 602 | 1000 | f9022784f98a… |
| `fonts/LivornaBold.ttf` | Livorna /  | Bold /  | TrueType (glyf) | 212 | 2048 | 2835ca1e56f9… |
| `fonts/LivornaRegular.ttf` | Livorna /  | Regular /  | TrueType (glyf) | 212 | 2048 | c2a6e2ad3295… |

### מצבי הקורפוס (תוכן) לפי ענף/תוצר

| מקור | מספר סימנים/קבצים | הערות |
|---|---|---|
| `main/book.tex` (נבנה 30.11.2026) | 138 סימנים, 35 הלכות, 1 חלק | גופן `FbwLivorna (1).otf`; 1 פקודות `\footnote` בגוף; 1327 סימני צד; 223 כותרות משנה |
| `main/book.pdf` | 251 עמודים | Producer LuaTeX-1.24.0; גופנים FontbitLivorna + FontbitLivorna-Bold (subset) |
| `2/book.tex` | 5 סימנים | גופן `LivornaRegular.ttf`; 0 פקודות `\footnote` |
| `2/book.pdf` | 14 עמודים | גופנים Livorna + Livorna-Bold (subset) |
| `main/book-plan.json` | 549 סיווגים (547 שו"ת, 2 הקדמות) | סיווג שמור, ללא קבצי DOCX בענף |
| `main/proofread-cache.json` | 355 רשומות | 355 מתוכן בתוכנית הספר |
| `main/section-notes-cache.json` | 542 רשומות | ציוני צד |
| `2/book-plan.json` | 134 סיווגים | תת-קבוצה של main: 134 מתוך 134 |
| `2/proofread-cache.json` | 134 רשומות | תת-קבוצה של main: 134 מתוך 134 |
| `2.0.0RED/input_docx` | 528 קובצי DOCX | 412 מתוכם מופיעים ב-`book-plan.json` של main; 218 ב-`proofread-cache.json` של main; 116 אינם בתוכנית; 137 סיווגים ללא קובץ |

| `2.0.0RED/input_docx` — התאמה לפי שם קובץ מדויק | 412 מתוך 528 ב-plan של main; 218 ב-proofread-cache של main |
| `2.0.0RED/input_docx` — התאמה לאחר נרמול שמות (NFKC, הסרת סימני כיוון וסיומת .docx, איחוד גרשיים) | 412 ב-plan; 218 ב-proofread-cache; 116 קבצים שאינם ב-plan; 136 סיווגים ב-plan ללא קובץ; 136 רשומות הגהה ללא קובץ |
| `2.0.0RED/qa-report.json` (generatedAt 2026-12-13T21:28:41.586Z — לפני הוספת קובצי ה-DOCX לענף) | totalFiles=353, totalSimanim=353, totalPages=1076; ה-PDF של RED בענף נבנה מ-353 קבצים שהיו בתיקייה בעת הבנייה ולא מ-528 הקבצים שנוספו אחר כך |

### `qa-report.json` — השוואת שדות: main (2026-11-30) מול 2.0.0RED (2026-12-13)

| key | main | 2.0.0RED |
|---|---|---|
| `bookTitle` | 'מעט צרי' | 'מעט צרי' |
| `buildSeconds` | 143.98 | 21.45 |
| `conservation` | dict[4] | dict[4] |
| `contentPreserved` | (חסר ב-main) | False |
| `corruptMetadataCount` | 0 | 0 |
| `engine` | (חסר ב-main) | 'RED (Tora_Book_Typesetter_Red_Work_2) — 2.0.0RED' |
| `generatedAt` | '2026-11-30T15:04:55.023Z' | '2026-12-13T21:28:41.586Z' |
| `layoutHash` | (חסר ב-main) | '0b9982a7dbb33912' |
| `missingGlyphs` | list[0] | list[0] |
| `overfullBoxes` | list[0] | list[0] |
| `shamAlerts` | list[0] | list[0] |
| `sparseLinesCount` | 120 | 0 |
| `sparseLinesSample` | list[25] | list[0] |
| `status` | 'warnings' | 'clean' |
| `strippedEditorial` | 0 | 0 |
| `strippedPua` | 0 | 0 |
| `strippedPuaFiles` | list[0] | list[0] |
| `totalFiles` | 138 | 353 |
| `totalFrontItems` | 0 | 0 |
| `totalPages` | 251 | 1076 |
| `totalSimanim` | 138 | 353 |
| `unbalancedParens` | list[1] | list[0] |

---

## נספח ב — מאקרו-יסוד של LaTeX בספר הישן (`audit/stage1_macro_summary.md`)

### מאקרו-יסוד: כל הפקודות והסביבות בשימוש בגוף `main/book.tex` (מיון לפי תדירות)

| פקודה/סביבה | בגוף main/book.tex | בגוף 2/book.tex | הוגדרה ב-build.js (main / 2) | סופקה על ידי | ייצוג ראשון ב-RED | הפניות במתאם | הפניות ב-build.js של RED |
|---|---|---|---|---|---|---|---|
| `\tparen` | 1799 | 93 | yes / yes | (builder-defined) | unwrapped to plain text — no smaller-paren span | 1 | 4 |
| `\torahpar` | 1475 | 61 | yes / yes | (builder-defined) | body line; window via engine first-word-mode (windowLines NOT passed) | 0 | 0 |
| `\torahsidemark` | 1327 | 0 | yes / no | (builder-defined) | כותרת 7 - … line (margin-note mode; suppressed under 140 chars since previous note unless manual) | 1 | 0 |
| `\par` | 1090 | 26 | no / no | TeX/LuaTeX primitive | to be reviewed (Stage 4) | 0 | 0 |
| `\hspace` | 954 | 15 | no / no | latex.ltx (LaTeX kernel) | no horizontal-space line in RED source (dropped) | 0 | 0 |
| `\vspace` | 569 | 20 | no / no | latex.ltx (LaTeX kernel) | no vertical-space line in RED source (dropped) | 0 | 0 |
| `\textbf` | 554 | 19 | no / no | latex.ltx (LaTeX kernel) | inline font range <TorahBold>…</> (latexToRedLine) | 4 | 8 |
| `\noindent` | 545 | 13 | no / no | TeX/LuaTeX primitive | to be reviewed (Stage 4) | 0 | 0 |
| `\dotfill` | 319 | 5 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\pageref` | 319 | 5 | no / no | latex.ltx (LaTeX kernel) | index entries rebuilt from collectSimanFolios (positional) | 1 | 0 |
| `\torahshortpar` | 273 | 14 | yes / yes | (builder-defined) | body line (no window) | 0 | 0 |
| `\torahsubhead` | 223 | 8 | yes / yes | (builder-defined) | כותרת 5 - … line | 0 | 0 |
| `\begin{multicols}` | 139 | 6 | no / no | multicol.sty | engine column flow ('balance-chapter-end'); no explicit block in RED source | 0 | 0 |
| `\torahornament` | 139 | 6 | yes / yes | (builder-defined) | post-layout vector ornament in decorateTorah (no reserved space; skipped when near page bottom) | 1 | 0 |
| `\simanheader` | 138 | 5 | yes / yes | (builder-defined) | כותרת 2 - [שאלה: ]<question> line (buildRedSource) | 1 | 0 |
| `\tocsiman` | 138 | 5 | yes / yes | (builder-defined) | engine TOC generated from headings | 0 | 0 |
| `\nopagebreak` | 42 | 8 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\setHalachaTab` | 37 | 0 | yes / no | (builder-defined) | NOT MAPPED (edgeTabs has no adapter mapping) | 0 | 0 |
| `\label` | 35 | 4 | no / no | latex.ltx (LaTeX kernel) | dropped (anchors are not text) | 1 | 0 |
| `\tochalacha` | 35 | 4 | yes / yes | (builder-defined) | engine TOC generated from headings | 0 | 0 |
| `\torahhalacha` | 35 | 4 | yes / yes | (builder-defined) | כותרת 3 - <halacha> line | 0 | 0 |
| `\fontsize` | 30 | 13 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\selectfont` | 30 | 13 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\centering` | 22 | 4 | no / no | latex.ltx (LaTeX kernel) | dropped (heading modes decide alignment) | 0 | 0 |
| `\\` | 7 | 5 | no / no | TeX primitive (line break) | to be reviewed (Stage 4) | 0 | 0 |
| `\textwidth` | 5 | 0 | no / no | plain TeX parameter (built into the format) | to be reviewed (Stage 4) | 0 | 0 |
| `\clearpage` | 4 | 3 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\rule` | 4 | 0 | no / no | latex.ltx (LaTeX kernel) | NOT MAPPED in adapter | 0 | 0 |
| `\setlength` | 4 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\torahheadingfont` | 4 | 0 | yes / no | (builder-defined) | implicit (font family TorahHead chosen by adapter) | 0 | 0 |
| `\begin{center}` | 3 | 3 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\gdef` | 2 | 2 | no / no | TeX/LuaTeX primitive | to be reviewed (Stage 4) | 0 | 0 |
| `\currentHalacha` | 2 | 2 | yes / yes | (builder-defined) | to be reviewed (Stage 4) | 0 | 0 |
| `\thispagestyle` | 2 | 1 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\blacklozenge` | 2 | 0 | no / no | amssymb.sty | to be reviewed (Stage 4) | 0 | 0 |
| `\color` | 2 | 0 | no / no | xcolor.sty | NOT MAPPED in adapter (text colour) | 0 | 0 |
| `\fboxrule` | 2 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\fboxsep` | 2 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\fcolorbox` | 2 | 0 | no / no | xcolor.sty | to be reviewed (Stage 4) | 0 | 0 |
| `\raisebox` | 2 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |
| `\headsepdot` | 1 | 1 | yes / yes | (builder-defined) | to be reviewed (Stage 4) | 0 | 0 |
| `\settorahfont` | 1 | 1 | yes / yes | (builder-defined) | to be reviewed (Stage 4) | 0 | 0 |
| `\tocpart` | 1 | 1 | yes / yes | (builder-defined) | engine TOC generated from headings (no TOC lines in RED source) | 0 | 0 |
| `\torahpart` | 1 | 1 | yes / yes | (builder-defined) | כותרת 1 - <part> - <first halacha> line | 0 | 0 |
| `\null` | 1 | 0 | no / no | TeX/LuaTeX primitive | to be reviewed (Stage 4) | 0 | 0 |
| `\showpageborderfalse` | 1 | 0 | no / no | (builder-defined newif: showpageborder) | to be reviewed (Stage 4) | 0 | 0 |
| `\showpagebordertrue` | 1 | 0 | no / no | (builder-defined newif: showpageborder) | to be reviewed (Stage 4) | 0 | 0 |
| `\textheight` | 1 | 0 | no / no | plain TeX parameter (built into the format) | to be reviewed (Stage 4) | 0 | 0 |
| `\begin{minipage}` | 1 | 0 | no / no | latex.ltx (LaTeX kernel) | to be reviewed (Stage 4) | 0 | 0 |

### מאקרו-יסוד שהוגדרו ב-builder אך אינם בשימוש בשני ספרי ה-book.tex השמורים

| שם | סוג | הוגדר ב-main | הוגד ב-2 | nargs | ראש ההגדרה |
|---|---|---|---|---|---|
| `rm` | babelfont-family | no | yes |  | [branch 2] \\babelfont{rm}[${opts.join(', ')}]{${regFile}}`; } } return `\\babelfont{rm}[Script=Hebrew, Renderer=HarfBuzz, AutoFakeBold=2.2]{${fontName}}`; } // --- קריאת קובץ Word… |
| `torah@fncnt` | count-register | yes | no |  | \newcount\torah@fncnt \newcommand{\torahfn}[1]{% \global\advance\torah@fncnt by 1\relax \nobreak\footnote{\protected@write\@auxout{}{\string\torahfnpage{\the\torah@fncnt… |
| `torah@poscnt` | count-register | yes | no |  | \newcount\torah@poscnt \newcommand{\torahsidemark}[1]{% \global\advance\torah@poscnt by 1\relax \edef\torah@curid{tpos@\the\torah@poscnt}% \savepos \protected@write\@aux… |
| `siman` | counter | yes | yes |  | \newcounter{siman} \newsavebox{\simanmeasurebox} \newcommand{\simanheader}[3]{% \par\refstepcounter{siman}% \label{#1}% \sbox{\simanmeasurebox}{% \begin{minipage}{\textw… |
| `hebrew_gematria` | lua-function (inside directlua/luacode in preamble) | yes | yes |  | function hebrew_gematria(num, gershayim) num = tonumber(num) or 0 if num <= 0 then return tostring(num) end |
| `@makefnmark` | macro | yes | no |  | \\renewcommand{\\@makefnmark}{\\hbox{\\@textsuperscript{\\normalfont(\\@thefnmark)}}}' : ''} \renewcommand{\@makefntext}[1]{% \parindent 0pt% \noindent\fontsize{${fnFont… |
| `@makefntext` | macro | yes | yes | 1 | \renewcommand{\@makefntext}[1]{% \parindent 0pt% \noindent\fontsize{${fnFontPt.toFixed(2)}pt}{${(fnFontPt * 1.28).toFixed(2)}pt}\selectfont \textbf{${fnMarkParens ? '(\\… |
| `bookCopyrightText` | macro | yes | yes |  | \newcommand{\bookCopyrightText}{${config.showCopyrightFooter ? escapeLatex((config.copyrightText \|\| '<מוסתר — טקסט זכויות ברירת המחדל של build.js:82>').trim()) : ''}} ${… |
| `bookPageNoteText` | macro | yes | yes |  | \newcommand{\bookPageNoteText}{${config.showPageNote ? escapeLatex((config.pageNote \|\| '').trim()) : ''}} \newcommand{\bookCopyrightText}{${config.showCopyrightFooter ? … |
| `bookTitleText` | macro | yes | yes |  | \newcommand{\bookTitleText}{${escapeLatex(bookTitle)}} \newcommand{\currentHalacha}{} \newcommand{\headsepdot}{\hspace{0.45em}\raisebox{0.12ex}{\scriptsize$\blacklozenge… |
| `columnseprulecolor` | macro | yes | no |  | \\def\\columnseprulecolor{\\color{black!35}}` : ''} \setlength{\multicolsep}{5pt plus 2pt minus 1pt} ${config.keepQuestionWithAnswer !== false ? '\\premulticols=5\\basel… |
| `currentTabLabel` | macro | yes | no |  | \newcommand{\currentTabLabel}{} \newcommand{\currentTabY}{-120} \newcommand{\setHalachaTab}[2]{\gdef\currentTabY{#1}\gdef\currentTabLabel{#2}} ${(config.edgeTabs && conf… |
| `currentTabY` | macro | yes | no |  | \newcommand{\currentTabY}{-120} \newcommand{\setHalachaTab}[2]{\gdef\currentTabY{#1}\gdef\currentTabLabel{#2}} ${(config.edgeTabs && config.sectionNotesMode !== 'margin'… |
| `footnoterule` | macro | yes | yes |  | \\renewcommand{\\footnoterule}{\\kern-3pt \\centerline{\\rule{${fnRuleFrac}\\textwidth}{0.45pt}} \\kern 4pt}` : `\\renewcommand{\\footnoterule}{\\kern-3pt \\hrule width … |
| `footrulewidth` | macro | yes | yes |  | \renewcommand{\footrulewidth}{0pt} ${footBlocks} ${headBlocks}`; } function buildSimanHeaderMacro() { const simStyle = config.simanHeaderStyle \|\| 'classic'; const qStyle… |
| `headornament` | macro | yes | yes |  | \newcommand{\headornament}{% \hspace{0.55em}% \raisebox{0.15ex}{\scriptsize$\blacklozenge$}% \hspace{0.55em}% } \newcommand{\headrulefill}{\hspace{0.75em}\leaders\hrule … |
| `headrulefill` | macro | yes | yes |  | \newcommand{\headrulefill}{\hspace{0.75em}\leaders\hrule height 0.95pt\hfill\hspace{0.75em}} \newcommand{\bookPageNoteText}{${config.showPageNote ? escapeLatex((config.p… |
| `headrulewidth` | macro | yes | yes |  | \renewcommand{\headrulewidth}{${headRuleW}} \renewcommand{\footrulewidth}{0pt} ${footBlocks} ${headBlocks}`; } function buildSimanHeaderMacro() { const simStyle = config… |
| `hebgem` | macro | yes | yes | 1 | \newcommand{\hebgem}[1]{\directlua{tex.sprint(hebrew_gematria(\the\numexpr#1\relax, false))}} \newcommand{\hebgemg}[1]{\directlua{tex.sprint(hebrew_gematria(\the\numexpr… |
| `hebgemg` | macro | yes | yes | 1 | \newcommand{\hebgemg}[1]{\directlua{tex.sprint(hebrew_gematria(\the\numexpr#1\relax, true))}} \renewcommand{\thepage}{${thePageExpr}} \renewcommand{\thefootnote}{${confi… |
| `string` | macro | yes | no |  | \gdef\string\csname\space\torah@curid\string\endcsname{\noexpand\the\noexpand\lastxpos}}% \hbox dir TLT to 0pt{% \@ifundefined{\torah@curid}{% \kern 0.28cm \raisebox{0pt… |
| `thefootnote` | macro | yes | yes |  | \renewcommand{\thefootnote}{${config.footnoteGershayim ? '\\hebgemg{\\value{footnote}}' : '\\hebgem{\\value{footnote}}'}} \setlength{\columnsep}{${colSep}cm} ${colRulePt… |
| `thepage` | macro | yes | yes |  | \renewcommand{\thepage}{${thePageExpr}} \renewcommand{\thefootnote}{${config.footnoteGershayim ? '\\hebgemg{\\value{footnote}}' : '\\hebgem{\\value{footnote}}'}} \setlen… |
| `tocfront` | macro | yes | no | 2 | \newcommand{\tocfront}[2]{% \par\vspace{0.35em}% \noindent\textbf{\fontsize{11.5pt}{15pt}\selectfont #1}\hspace{0.4em}\dotfill\hspace{0.4em}\textbf{\pageref{#2}}\par } \… |
| `torah@curid` | macro | yes | no |  | \edef\torah@curid{tpos@\the\torah@poscnt}% \savepos \protected@write\@auxout{}{\string\expandafter\string\gdef\string\csname\space\torah@curid\string\endcsname{\noexpand… |
| `torahfn` | macro | yes | no | 1 | \newcommand{\torahfn}[1]{% \global\advance\torah@fncnt by 1\relax \nobreak\footnote{\protected@write\@auxout{}{\string\torahfnpage{\the\torah@fncnt}{\arabic{page}}}#1}% … |
| `torahfnpage` | macro | yes | no | 2 | \newcommand{\torahfnpage}[2]{} \makeatletter \newcount\torah@fncnt \newcommand{\torahfn}[1]{% \global\advance\torah@fncnt by 1\relax \nobreak\footnote{\protected@write\@… |
| `torahfrontmidhead` | macro | yes | no | 1 | \newcommand{\torahfrontmidhead}[1]{% \par\addvspace{0.85em plus 2pt minus 1pt}% {\centering\torahheadingfont\fontsize{${(baseSize * 1.08).toFixed(2)}pt}{${lineSkip}pt}\s… |
| `torahfrontpar` | macro | yes | no | 2 | \newcommand{\torahfrontpar}[2]{% \par\addvspace{0.52em plus 1.5pt minus 1pt}% \begingroup \settorahfont ${centerSkips} \noindent${openerFontExpr}\hspace{0.48em}#2\par \e… |
| `torahfrontsection` | macro | yes | no | 3 | \newcommand{\torahfrontsection}[3]{% \clearpage \phantomsection \label{#2}% \gdef\currentHalacha{#3}% \vspace*{0.35cm}% {\centering\textbf{\torahheadingfont\fontsize{18.… |
| `torahinlinetag` | macro | yes | no | 1 | \newcommand{\torahinlinetag}[1]{% \par\addvspace{0.55em plus 1pt minus 0.5pt}% \noindent{\color{black!68}\vrule width 2.2pt height 1.85ex depth 0.35ex\hspace{0.4em}\font… |
| `torahprosepar` | macro | yes | no | 1 | \newcommand{\torahprosepar}[1]{% \par\addvspace{0.5em plus 2pt minus 1pt}% \begingroup \settorahfont \noindent\hspace*{1em}#1\par \endgroup } \newcommand{\torahfrontpar}… |
| `showpageborder` | newif | yes | no |  | \\newif\\ifshowpageborder\\showpagebordertrue\n'; if (config.pageBorderStyle === 'single' \|\| config.pageBorderStyle === 'double') { const m1 = 20; const w1 = (tabM.paper… |
| `@auxout` | preamble-only-control-sequence | no | no |  |  |
| `@ifundefined` | preamble-only-control-sequence | no | no |  |  |
| `@nameuse` | preamble-only-control-sequence | no | no |  |  |
| `@thefnmark` | preamble-only-control-sequence | no | no |  |  |
| `addvspace` | preamble-only-control-sequence | no | no |  |  |
| `advance` | preamble-only-control-sequence | no | no |  |  |
| `arabic` | preamble-only-control-sequence | no | no |  |  |
| `babelfont` | preamble-only-control-sequence | no | no |  |  |
| `babelprovide` | preamble-only-control-sequence | no | no |  |  |
| `baselineskip` | preamble-only-control-sequence | no | no |  |  |
| `begingroup` | preamble-only-control-sequence | no | no |  |  |
| `bfseries` | preamble-only-control-sequence | no | no |  |  |
| `cdot` | preamble-only-control-sequence | no | no |  |  |
| `clubpenalty` | preamble-only-control-sequence | no | no |  |  |
| `colorbox` | preamble-only-control-sequence | no | no |  |  |
| `columnsep` | preamble-only-control-sequence | no | no |  |  |
| `columnwidth` | preamble-only-control-sequence | no | no |  |  |
| `csname` | preamble-only-control-sequence | no | no |  |  |
| `detokenize` | preamble-only-control-sequence | no | no |  |  |
| `dimen` | preamble-only-control-sequence | no | no |  |  |
| `dimexpr` | preamble-only-control-sequence | no | no |  |  |
| `directlua` | preamble-only-control-sequence | no | no |  |  |
| `displaywidowpenalty` | preamble-only-control-sequence | no | no |  |  |
| `documentclass` | preamble-only-control-sequence | no | no |  |  |
| `dp` | preamble-only-control-sequence | no | no |  |  |
| `edef` | preamble-only-control-sequence | no | no |  |  |
| `else` | preamble-only-control-sequence | no | no |  |  |
| `emergencystretch` | preamble-only-control-sequence | no | no |  |  |
| `empty` | preamble-only-control-sequence | no | no |  |  |
| `endcsname` | preamble-only-control-sequence | no | no |  |  |
| `endgroup` | preamble-only-control-sequence | no | no |  |  |
| `expandafter` | preamble-only-control-sequence | no | no |  |  |
| `fancyfoot` | preamble-only-control-sequence | no | no |  |  |
| `fancyhead` | preamble-only-control-sequence | no | no |  |  |
| `fancyhf` | preamble-only-control-sequence | no | no |  |  |
| `fi` | preamble-only-control-sequence | no | no |  |  |
| `footnote` | preamble-only-control-sequence | no | no |  |  |
| `frenchspacing` | preamble-only-control-sequence | no | no |  |  |
| `global` | preamble-only-control-sequence | no | no |  |  |
| `hangafter` | preamble-only-control-sequence | no | no |  |  |
| `hangindent` | preamble-only-control-sequence | no | no |  |  |
| `hbox` | preamble-only-control-sequence | no | no |  |  |
| `hfill` | preamble-only-control-sequence | no | no |  |  |
| `hrule` | preamble-only-control-sequence | no | no |  |  |
| `hss` | preamble-only-control-sequence | no | no |  |  |
| `ht` | preamble-only-control-sequence | no | no |  |  |
| `hypersetup` | preamble-only-control-sequence | no | no |  |  |
| `if` | preamble-only-control-sequence | no | no |  |  |
| `ifdim` | preamble-only-control-sequence | no | no |  |  |
| `ifnum` | preamble-only-control-sequence | no | no |  |  |
| `ifshowpageborder` | preamble-only-control-sequence | no | no |  |  |
| `ifx` | preamble-only-control-sequence | no | no |  |  |
| `ignorespaces` | preamble-only-control-sequence | no | no |  |  |
| `kern` | preamble-only-control-sequence | no | no |  |  |
| `lastxpos` | preamble-only-control-sequence | no | no |  |  |
| `leaders` | preamble-only-control-sequence | no | no |  |  |
| `leftskip` | preamble-only-control-sequence | no | no |  |  |
| `makeatletter` | preamble-only-control-sequence | no | no |  |  |
| `makeatother` | preamble-only-control-sequence | no | no |  |  |
| `makebox` | preamble-only-control-sequence | no | no |  |  |
| `multicolsep` | preamble-only-control-sequence | no | no |  |  |
| `needspace` | preamble-only-control-sequence | no | no |  |  |
| `newcommand` | preamble-only-control-sequence | no | no |  |  |
| `newcount` | preamble-only-control-sequence | no | no |  |  |
| `newcounter` | preamble-only-control-sequence | no | no |  |  |
| `newif` | preamble-only-control-sequence | no | no |  |  |
| `newsavebox` | preamble-only-control-sequence | no | no |  |  |
| `nobreak` | preamble-only-control-sequence | no | no |  |  |
| `noexpand` | preamble-only-control-sequence | no | no |  |  |
| `numexpr` | preamble-only-control-sequence | no | no |  |  |
| `pagestyle` | preamble-only-control-sequence | no | no |  |  |
| `paperwidth` | preamble-only-control-sequence | no | no |  |  |
| `parbox` | preamble-only-control-sequence | no | no |  |  |
| `pardir` | preamble-only-control-sequence | no | no |  |  |
| `parfillskip` | preamble-only-control-sequence | no | no |  |  |
| `parindent` | preamble-only-control-sequence | no | no |  |  |
| `parskip` | preamble-only-control-sequence | no | no |  |  |
| `phantomsection` | preamble-only-control-sequence | no | no |  |  |
| `premulticols` | preamble-only-control-sequence | no | no |  |  |
| `protected@write` | preamble-only-control-sequence | no | no |  |  |
| `quad` | preamble-only-control-sequence | no | no |  |  |
| `raggedcolumns` | preamble-only-control-sequence | no | no |  |  |
| `raggedleft` | preamble-only-control-sequence | no | no |  |  |
| `raggedright` | preamble-only-control-sequence | no | no |  |  |
| `refstepcounter` | preamble-only-control-sequence | no | no |  |  |
| `relax` | preamble-only-control-sequence | no | no |  |  |
| `renewcommand` | preamble-only-control-sequence | no | no |  |  |
| `rightskip` | preamble-only-control-sequence | no | no |  |  |
| `rotatebox` | preamble-only-control-sequence | no | no |  |  |
| `savepos` | preamble-only-control-sequence | no | no |  |  |
| `sbox` | preamble-only-control-sequence | no | no |  |  |
| `scriptsize` | preamble-only-control-sequence | no | no |  |  |
| `space` | preamble-only-control-sequence | no | no |  |  |
| `textdir` | preamble-only-control-sequence | no | no |  |  |
| `the` | preamble-only-control-sequence | no | no |  |  |
| `tolerance` | preamble-only-control-sequence | no | no |  |  |
| `usebox` | preamble-only-control-sequence | no | no |  |  |
| `usepackage` | preamble-only-control-sequence | no | no |  |  |
| `value` | preamble-only-control-sequence | no | no |  |  |
| `vrule` | preamble-only-control-sequence | no | no |  |  |
| `wd` | preamble-only-control-sequence | no | no |  |  |
| `widowpenalty` | preamble-only-control-sequence | no | no |  |  |
| `chalonbox` | savebox | yes | yes |  | \newsavebox{\chalonbox} \newcommand{\torahpar}[3]{% \par\addvspace{${parGapEm}em plus 0.4pt minus 1pt}% \begingroup \settorahfont \clubpenalty=10000 \sbox{\chalonbox}{${… |
| `simanmeasurebox` | savebox | yes | no |  | \newsavebox{\simanmeasurebox} \newcommand{\simanheader}[3]{% \par\refstepcounter{siman}% \label{#1}% \sbox{\simanmeasurebox}{% \begin{minipage}{\textwidth}% \centering $… |

קובצי TeX שנטענו בהידור הישן ושימשו לסיווג: `babel-ca-hebrew.tex`, `babel.sty`, `babel-hebrew.tex`, `luababel.def`, `nil.ldf`, `bigintcalc.sty`, `bitset.sty`, `gettitlestring.sty`, `iftex.sty`, `ifvtex.sty`, `infwarerr.sty`, `intcalc.sty`, `kvdefinekeys.sty`, `ltxcmds.sty`, `pdfescape.sty`, `pdftexcmds.sty`, `stringenc.sty`, `uniquecounter.sty`, `amsfonts.sty`, `amssymb.sty`, `article.cls`, `fontenc.sty`, `fontmath.ltx`, `latex.ltx`, `epstopdf-base.sty`, `etoolbox.sty`, `fancyhdr.sty`, `fontspec-luatex.sty`, `fontspec.cfg`, `fontspec.sty`, `geometry.sty`, `color.cfg`, `graphics.cfg`, `luatex.def`, `graphics.sty`, `graphicx.sty`, `keyval.sty`, `mathcolor.ltx`, `trig.sty`, `hycolor.sty`, `hluatex.def`, `hyperref.sty`, `pd1enc.def`, `puenc.def`, `kvoptions.sty`, `kvsetkeys.sty`, `l3backend-luatex.def`, `epstopdf-sys.cfg`, `nameref.sty`, `needspace.sty`, `refcount.sty`, `rerunfilecheck.sty`, `multicol.sty`, `url.sty`, `xcolor.sty`, `ctablestack.sty`, `luatexbase.sty`

---

# דוח שלב 1 — השוואה שיטתית בין הענפים

| שדה | תוכן |
|---|---|
| **שלב** | 1 — הבנת הקוד הקודם: השוואה בין `main`, `2` ו-`2.0.0RED` |
| **מטרה** | לקבוע מה משותף לענפים ומה שונה בהם, מה עבר מהכלי הישן אל המנוע החדש ומה לא, ואילו מפתחות תצורה אינם פועלים עוד |
| **קבצים שנבדקו** | עצי הקבצים המלאים של `main`, `2` ו-`2.0.0RED`; `build.js` בשלושת הענפים; `index.html` ו-`ui-server.js`; `config.json` ו-`config.personal.bak.json` (הערך של שדה המפתח הוסתר ולא נקרא); `book.tex`, `book-plan.json`, `proofread-cache.json`, `section-notes-cache.json`, `style-profiles.json`, `qa-report.json`; 119 קבצי `red-engine/` ו-`red-renderer.js` (חיפוש הפניות בלבד); 57 קובצי TeX שנטענו בהידור הישן |
| **קבצים ששונו** | אף קובץ קיים. נוספו קבצי ביקורת בלבד |
| **פקודות** | `stage1_compare.py <repo> <wt-main> <wt-2> <wt-red> <audit-dir>`; `stage1_macro_inventory.py <wt-main> <wt-2> <wt-red> <audit-dir> <texmf-dist> <book.run2.log>`; `stage1_report.py <audit-dir>` (שלושתן ב-`scripts/`) |
| **תוצרים** | `audit/LEGACY_BRANCH_COMPARISON.md` (ניתוח + שני נספחים); `audit/FILE_PROVENANCE.csv` (168 שורות); `audit/CONFIG_CATALOG.csv` (73 מפתחות); `audit/LEGACY_MACRO_INVENTORY.csv` (186 שורות); `audit/stage1_tables.md`; `audit/stage1_macro_summary.md`; `audit/diffs/*.diff` |
| **ממצאים** | `2` הוא הדור הקודם של `main` ומטמוניו תת-קבוצה שלו; `2.0.0RED` שומר את התצורה והממשק אך מחליף את 8 פונקציות העימוד במתאם ובמנוע חדשים; `\tparen`, `\hspace` ו-`\vspace` אינם מיוצגים כמו בספר הישן; 15 מפתחות תצורה אינם נקראים במתאם; שני מצבי תוכן שונים; 3.05 עמודים לסימן ב-RED לעומת 1.82 בספר הישן; `status: clean` לצד `contentPreserved: false` |
| **תקלות פתוחות** | מקור ההפרש בעמודים לסימן; 151 פקודות שסומנו "לבדיקה בשלב 4"; אימות המיפוי מול התנהגות בפועל של המנוע (שלבים 5–6) |
| **מה הוכח** | מה קיים בכל ענף ומה ההבדל ביניהם, מתוך אובייקטי git; אילו פקודות LaTeX בגוף הספר הישן הוגדרו בכלי הישן ואילו סופקו על ידי חבילות (אין פקודה בלי מקור מזוהה); מה עושה המתאם של RED עם כל פקודה, לפי הפניות בקוד |
| **מה לא הוכח** | שהמיפוי הראשון של הפקודות מתאים למה שהמנוע עושה בפועל (נבדק רק בקוד, לא בהרצה); איכות העימוד של מי מהספרים; שהגדרות התצורה המחויבות הן אלה שבהן נבנה הספר הישן |
| **SHA של `2.0.0RED` שנבדק** | `6a331330bcdfd6caccdfef353f8bc6e7ea450bf8` |
| **החלצת מעבר** | **PASS** להשוואת הענפים ולמאקרו-יסוד. הסטטוס הכולל נשאר `IN PROGRESS` |
