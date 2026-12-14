# -*- coding: utf-8 -*-
"""Stage 4 data: semantics of every LaTeX command found in the legacy output.

Key = the `name` column of audit/LEGACY_MACRO_INVENTORY.csv (186 rows).
Fields per entry:
  syntax  exact syntax as emitted by main/build.js
  prog    what the builder code does with it (programmatic meaning)
  typo    typographic effect in the legacy PDF
  flow    'זרימה' (takes space / moves text) | 'ציור בלבד' | 'זרימה וציור'
          | 'תשתית' (preamble only, no direct ink)
  red     intended RED representation (what the new engine must do to keep
          the typographic intent; "good typesetting", not pixel identity)
  cur     current adapter state: נשמר | הומר | הושמט | לא רלוונטי
  ev      evidence (file:line)
  chk     נבדק בקוד | נמדד ב-PDF | לא נבדק
  note    free text
Entries missing here fall back to a generic "לא נבדק" row (reported by the builder).
"""

FLOW = 'זרימה'
DRAW = 'ציור בלבד'
BOTH = 'זרימה וציור'
INFRA = 'תשתית'

B = 'main/build.js'
R = '2.0.0RED/red-renderer.js'
T = 'main/book.tex'

MACROS = {}


def m(name, syntax, prog, typo, flow, red, cur, ev, chk, note=''):
    MACROS[name] = dict(syntax=syntax, prog=prog, typo=typo, flow=flow, red=red,
                        cur=cur, ev=ev, chk=chk, note=note)


# ---------------------------------------------------------------- builder macros used in the body
m('torahpar', r'\torahpar{<מילת פתיחה>}{<שאר הפסקה>}{<טקסט חוזר>}',
  'formatAnswerParagraph (build.js:654) קורא ל-splitFirstWordLatex, מפרק את המילה הראשונה ומעביר את שאר הפסקה דרך styleParensInLatex; כל פסקת תשובה שאורכה הטהור ≥ 95 תווים (שני טורים) או ≥ 170 (טור אחד), כש-windowStyle אינו false',
  'פסקה עם "חלון": מילת הפתיחה מודגשת ומוגדלת פי openerScale (13.92pt לעומת 12pt), ו-windowLines השורות שאחריה נכנסות ברוחב מילת הפתיחה + 0.48em; מרווח אנכי של 0.48em לפני הפסקה; שורה אחרונה ממורכזת כש-centerLastLine',
  FLOW,
  'פסקת גוף עם גופן פתיח (first-word drop) בגודל openerScale, עומק חלון = windowLines שורות, מרווח פסקאות = paragraphGapEm, יישור שורה אחרונה לפי centerLastLine',
  'הומר', f'{B}:1959-1971; {R}:397-402, 654-681',
  'נמדד ב-PDF',
  'במתאם עומק החלון קבוע (4 כשהחלון פעיל) ו-windowLines אינו מועבר (TT-RED-006); paragraphGapEm אינו מועבר (TT-RED-004)')

m('torahshortpar', r'\torahshortpar{<מילת פתיחה>}{<שאר הפסקה>}{<טקסט חוזר>}',
  'formatAnswerParagraph לפסקאות קצרות מ-95 תווים (או 170 בטור אחד) או כש-windowStyle הוא false',
  'פסקה בלי חלון: מילת הפתיחה מודגשת ומוגדלת בתוך השורה, ללא כניסה; מרווח 0.48em לפני הפסקה; שורה אחרונה ממורכזת לפי centerLastLine',
  FLOW,
  'פסקת גוף ללא חלון, עם גופן פתיח מודגש ומוגדל בתוך השורה, מרווח paragraphGapEm ויישור שורה אחרונה לפי centerLastLine',
  'הומר', f'{B}:1973-1982; {R}:286-339',
  'נבדק בקוד',
  'במתאם המילה הראשונה חוזרת כטקסט רגיל עם \\textbf בלבד (הגדלה לא נשמרת אם אינה מיושמת במנוע)')

m('tparen', r'\tparen{(...)}',
  'styleParensInLatex (build.js:234) עוטף כל זוג סוגריים מאוזן ברמה העליונה של הפסקה; סוגריים פתוחים שלא נסגרו מקבלים "}" משלים',
  'הסוגריים ותוכנם מודפסים בגודל parenScale × גודל הגוף (10.20pt לעומת 12pt) ובמרווח שורות מותאם (13.80pt)',
  FLOW,
  'תחום טקסט (span) בגודל parenScale × גודל הגוף סביב תוכן הסוגריים כולל סימני הסוגריים עצמם',
  'הושמט', f'{B}:1897; {R}:286-339',
  'נמדד ב-PDF',
  'המתאם פורק את \\tparen לטקסט רגיל; 1,799 הופעות בגוף הספר הישן')

m('torahsubhead', r'\torahsubhead{<כותרת משנה>}',
  'formatAnswerParagraph כש-isSubheadPar מזהה כותרת משנה; סימני ההדגשה מוסרים ונקודה בסוף מוסרת',
  'כותרת משנה: מרווח 0.85em לפניה, ממורכזת, מודגשת, בגופן הכותרות ובגודל 12.96pt, ואחריה 0.25em בלי מעבר עמוד (nopagebreak); לפי subheadStyle מתווסף קו תחתון (underlined) או פס צד (side_accent)',
  FLOW,
  'כותרת מדרגה 5 בסגנון subheadStyle (ממורכזת מודגשת / קו תחתון / פס צד), עם מרווח 0.85em לפני ו-0.25em אחרי, ומניעת פיצול מהפסקה שאחריה',
  'הומר', f'{B}:1718-1736; {R}:388-389, 612-615, 672-675',
  'נמדד ב-PDF',
  'subheadStyle אינו מועבר למנוע (TT-RED-008)')

m('simanheader', r'\simanheader{sim:<מספר>}{<שאלה>}{<תווית תשובה>}',
  'buildSimanHeaderMacro (build.js:1526) והקריאה ב-main: מעלה את מונה הסימנים, מגדיר תווית לצורך תוכן העניינים והמפתח, מודד תיבה של כל בלוק השאלה ודורש מקום של גובה התיבה + 6 שורות (או 8 שורות כש-keepQuestionWithAnswer שקוב) כדי שהשאלה תישאר עם תחילת התשובה',
  'כותרת הסימן: שורת המספר בסגנון simanHeaderStyle (קלאסי: א\' בגופן כותרות מודגש 13.5pt; prefix_siman: "סימן" + מספר 14pt; decorated: שני קווים ומעוין; boxed: מסגרת), תווית "שאלה:" מודגשת 12.5pt, בלוק השאלה ברוחב 0.82 מרוחב השורה (12pt מודגש, או רגיל / רקע אפור / מסגרת / פס צד לפי questionBoxStyle), 1.2em ותווית "תשובה:" 11.5pt',
  FLOW,
  'בלוק כותרת סימן חוצה-טורים שאינו פותח עמוד חדש: מספר סימן בסגנון simanHeaderStyle, תווית שאלה, בלוק שאלה ברוחב 0.82 מבלוק הטקסט בסגנון questionBoxStyle, תווית תשובה; מניעת פיצול בין השאלה לשורות הראשונות של התשובה לפי keepQuestionWithAnswer',
  'הומר', f'{B}:1568-1598; {R}:379, 429-435, 652-657',
  'נמדד ב-PDF',
  'במתאם כל סימן נפתח בעמוד חדש (heading-2-mode = new-page) והשאלה הופכת לשורת כותרת אחת; סגנונות הכותרת ותיבת השאלה ממומשים חלקית בלבד (decorateTorah)')

m('torahornament', r'\torahornament',
  'buildOrnamentCommand (build.js:1347) לפי ornamentStyle; נקראת בסוף כל סימן ואחרי כל מאמר',
  'עיטור מפריד בתוך הזרימה: 0.55em, קווים ושלושה מעוינים ממורכזים (או קו / שלושה כוכבים / עיטור), 0.7em',
  FLOW,
  'אלמנט עימוד בתוך הזרימה ששומר לו מקום אנכי (בערך 1.25em + גובה העיטור) ואינו נדחס לתחתית הטור אם אין מקום',
  'הומר', f'{B}:1347-1398; {R}:824-861',
  'נמדד ב-PDF',
  'במתאם העיטור מצויר אחרי העימוד ללא שמירת מקום, ומושמט אם תחתית התוכן נמוכה מ-flowBottom - 20 (TT-RED-010)')

m('torahhalacha', r'\torahhalacha{<שם הלכה>}\label{hal:<מספר>}',
  'main: לכל הלכה, אחרי \\setHalachaTab; מגדיר את \\currentHalacha לכותרת העליונה',
  'כותרת הלכה: דורשת 9 שורות פנויות (needspace) כדי שלא תישאר בודדה בתחתית הטור, ממורכזת, מודגשת, בגופן הכותרות, 17.5pt, עם 0.5em לפניה ו-0.35em אחריה בלי מעבר עמוד; מעדכנת את שם ההלכה בכותרת העליונה',
  FLOW,
  'כותרת מדרגה 3 חוצה-טורים בגודל halachaFontSizePt, עם דרישת מקום של 9 שורות, מניעת פיצול מהתוכן שאחריה, וכמקור לשם ההלכה בכותרת העליונה',
  'הומר', f'{B}:1994-2002; {R}:382, 646-651',
  'נמדד ב-PDF',
  'במתאם כותרת ההלכה הראשונה של כל חלק אינה מודפסת ככותרת נפרדת: היא ממוזגת לתוך שורת החלק ("כותרת 1 - <חלק> - <הלכה ראשונה>") ומדולגת (red-renderer.js:633-651)')

m('torahpart', r'\torahpart{<שם חלק>}',
  'main: בתחילת כל חלק, אחרי \\setHalachaTab{-120}{}',
  'כותרת חלק: מעבר לעמוד חדש, מחיקת שם ההלכה הרצה, 0.8cm מהראש, כותרת ממורכזת מודגשת 19pt בגופן הכותרות, 0.5cm אחריה',
  FLOW,
  'כותרת מדרגה 1 שפותחת עמוד (שער-משנה) בגודל partFontSizePt',
  'הומר', f'{B}:1984-1992; {R}:376, 633-645',
  'נמדד ב-PDF',
  'במתאם שם ההלכה הראשונה משורשר לכותרת החלק, בניגוד לספר הישן שבו כותרת החלק היא שם החלק בלבד')

m('torahsidemark', r'\torahsidemark{<ציון שוליים>}',
  'formatAnswerParagraph: ציון שוליים (מהמטמון או ידני) מועבר כארגומנט שלישי ל-\\torahpar / \\torahshortpar ומודפס על ידי המאקרו בתוך הפסקה; מדוכא כשעברו פחות מ-140 תווים מהציון הקודם (למעט ציון ידני)',
  'הערת שול בשול החיצוני: תיבה ברוחב 1.6cm בגודל sectionNoteFontSizePt (7.5pt) מודגש, בגוון 78% שחור, בגובה הפסקה; ממוקמת משמאל לטור השמאלי או מימין לטור הימני לפי מיקום הפסקה, ללא תפיסת מקום בשורה',
  BOTH,
  'הערת שול בשול החיצוני בגודל sectionNoteFontSizePt, מיושרת לפסקה שאליה היא שייכת, בלי לשנות את רוחב הטור',
  'הומר', f'{B}:1935-1957; {R}:394, 663-668',
  'נמדד ב-PDF',
  'במתאם הציון הופך לשורת "כותרת 7" נפרדת; 1,327 הופעות בספר הישן')

m('torahfn', r'\torahfn{<טקסט הערה>}',
  'main (build.js:2384): כל \\footnote{…} שנוצר בתוך הפסקאות מוחלף ב-\\torahfn{…}; המאקרו מעלה מונה פנימי, אוסר שבירה לפני ההערה, מדפיס אותה ורושם את מספר העמוד שלה לקובץ ה-aux',
  'הערת שוליים מתחת לטור: מספר רץ או מתאפס לפי סימן, טקסט בגודל footnoteFontSizePt (8.5pt) ומרווח 10.88pt, קו מפריד ברוחב footnoteRuleWidthPct% מרוחב הטור',
  FLOW,
  'הערת שוליים בתחתית הטור בגודל footnoteFontSizePt, מספור לפי footnoteNumbering, סימן לפי footnoteMarkStyle, קו מפריד לפי footnoteRuleWidthPct ו-footnoteRuleAlign',
  'הומר', f'{B}:1903-1905; {R}:286-339',
  'לא נבדק',
  'אין אף הערת שוליים בגוף הספר הישן (0 הפעלות), ולכן התנהגות זו לא נמדדה בפועל')

m('torahfnpage', r'\torahfnpage{<מספר>}{<עמוד>}',
  'נכתב לקובץ ה-aux על ידי \\torahfn כדי לתעד באיזה עמוד הודפסה כל הערה', 'אין אפקט טיפוגרפי (מאקרו ריק בגוף)',
  INFRA, 'אין צורך: מספרי העמודים ידועים במנוע לאחר העימוד', 'לא רלוונטי', f'{B}:1900', 'לא נבדק')

m('torahfrontsection', r'\torahfrontsection{<כותרת>}{front:<מספר>}{<כותרת רצה>}',
  'main: לכל פריט פתיחה (הסכמה, הקדמה, מאמר)',
  'כותרת פתיח: מעבר לעמוד חדש, 0.35cm מהראש, כותרת ממורכזת מודגשת 18.5pt בגופן הכותרות, 0.45cm אחריה; מעדכנת את הכותרת העליונה',
  FLOW,
  'כותרת מדרגה 0 שפותחת עמוד חדש, בגודל 18.5pt, וכמקור לכותרת העליונה של אותו פריט',
  'הומר', f'{B}:2004-2011; {R}:373, 606-622',
  'נבדק בקוד',
  'במתאם רק ההסכמות נפלטות; רשימת postTocFrontItems (הקדמות ומאמרים) מחושבת ואינה משמשת לאחר מכן, כלומר פריטים אלה אינם מודפסים (red-renderer.js:605-622)')

m('torahprosepar', r'\torahprosepar{<פסקה>}',
  'formatFrontParagraph לפסקאות פתיחה בלי מילת פתיחה מודגשת',
  'פסקת פרוזה: כניסה של 1em בשורה הראשונה, מרווח 0.5em בין פסקאות',
  FLOW,
  'פסקת גוף עם כניסת שורה ראשונה של 1em ומרווח 0.5em',
  'הושמט', f'{B}:2013-2018; {R}:286-339',
  'לא נבדק',
  'בגוף הספר הישן אין הפעלות (אין פריטי הקדמה/מאמר); במתאם הכניסה (\\hspace*{1em}) מושמטת')

m('torahfrontpar', r'\torahfrontpar{<מילת פתיחה>}{<שאר הפסקה>}',
  'formatFrontParagraph לפסקאות פתיחה עם מילת פתיחה מודגשת',
  'פסקה בלי חלון: מילת פתיחה מודגשת 13.92pt, מרווח 0.52em, שורה אחרונה ממורכזת לפי centerLastLine',
  FLOW,
  'פסקת גוף עם גופן פתיח מודגש ומוגדל בתוך השורה (בלי חלון), מרווח 0.52em',
  'הומר', f'{B}:2020-2026; {R}:617-619',
  'לא נבדק',
  'במתאם נשארת רק ההדגשה (\\textbf); ההגדלה אינה נשמרת')

m('torahfrontmidhead', r'\torahfrontmidhead{<כותרת ביניים>}',
  'formatFrontParagraph לכותרות משנה בתוך פריט פתיחה',
  'כותרת ביניים בפתיח: ממורכזת, 12.96pt, ללא הדגשה, עם מרווח מעל ומתחת',
  FLOW,
  'כותרת משנה בלי הדגשה, ממורכזת, בגודל 12.96pt',
  'הומר', f'{B}:2028-2031; {R}:612-615',
  'לא נבדק',
  'במתאם היא הופכת ל"כותרת 5", שהיא כותרת משנה מודגשת של הגוף, כלומר ההבדל בין השניים אובד')

m('torahinlinetag', r'\torahinlinetag{<ציון>}',
  'formatAnswerParagraph כש-sectionNotesMode הוא inline: הציון מודפס כשורת תווית לפני הפסקה',
  'תווית בתוך הטור לפני הפסקה: פס אנכי וטקסט מודגש 9.84pt (bar), או תגית עם רקע אפור 9.60pt (pill), או טקסט מודגש עם מעוין 10.08pt (bold)',
  FLOW,
  'תווית פסקה בתוך הטור בסגנון inlineTagStyle (פס אנכי / תגית עם רקע / טקסט מודגש עם מעוין), בגודל 9.6–10.08pt',
  'הומר', f'{B}:1739-1753; {R}:391, 669-671',
  'לא נבדק',
  'inlineTagStyle אינו מועבר (TT-RED-008)')

m('torahheadingfont', r'\torahheadingfont',
  'buildFontSpecCommand (build.js:280): \\sffamily כש-headingFontName שונה מ-fontName, אחרת ריק',
  'מעביר את הטקסט שאחריו לגופן הכותרות',
  INFRA, 'משפחת הגופן לכותרות (TorahHead) כש-headingFontName שונה', 'הומר', f'{B}:280-289; {R}:229-259',
  'נבדק בקוד',
  'בספר הישן גופן הכותרות ריק, כלומר הכותרות מודפסות באותו גופן כמו גוף הספר')

m('setHalachaTab', r'\setHalachaTab{<y>}{<תווית>}',
  'main: לפני כל חלק (עם -120 ותווית ריקה) ולפני כל הלכה (עם מיקום ותווית מקוצרת); קובע את הערכים שקורא ה-hook של הלשוניות',
  'לשונית אפורה בשול החיצוני: 28.5×40pt, בגוון edgeTabShade%, עם תווית לבנה מודגשת 7.5pt; בעמוד אי-זוגי בקצה השמאלי ובזוגי בקצה הימני; פעילה רק כש-edgeTabs אמיתי ו-sectionNotesMode אינו margin',
  DRAW,
  'לשוניות צד בשול החיצוני לפי edgeTabs ו-edgeTabShade, מוזזות בהתאם לכיוון העמוד',
  'הושמט', f'{B}:1317-1345, 2053-2055; {R}:349-559',
  'לא נבדק',
  'אין מיפוי במתאם (TT-RED-008); בספר הישן עצמו הלשוניות אינן מודפסות מפני שה-hook אינו נקרא (37 הפעלות בגוף, 0 לשוניות ב-PDF)')

m('currentTabLabel', r'\currentTabLabel', 'תווית הלשונית הנוכחית (נקבעת על ידי \\setHalachaTab)', 'אין אפקט ישיר',
  INFRA, 'חלק ממנגנון הלשוניות', 'לא רלוונטי', f'{B}:2053', 'לא נבדק')
m('currentTabY', r'\currentTabY', 'מיקום הלשונית הנוכחית (נקבע על ידי \\setHalachaTab)', 'אין אפקט ישיר',
  INFRA, 'חלק ממנגנון הלשוניות', 'לא רלוונטי', f'{B}:2054', 'לא נבדק')

m('settorahfont', r'\settorahfont',
  'נקראת פעם אחת בתחילת המסמך; קובעת גודל גוף ומרווח שורות',
  'גודל גוף fontSize ומרווח שורות fontSize × lineSpacingFactor (12pt / 16.32pt)',
  INFRA, "body-font-size-pt ו-body-line-height", 'נשמר', f'{B}:1895; {R}:365-366', 'נמדד ב-PDF')

m('hebgem', r'\hebgem{<מספר>}', 'קריאה לפונקציית Lua hebrew_gematria ללא גרשיים', 'מספר באותיות (א, ב, יב)',
  BOTH, 'פונקציית גימטריה עם תיקוני צורה (רע→ער וכדומה)', 'הומר', f'{B}:106-130, 1875; {R}:728-743',
  'לא נבדק',
  'העתק הגימטריה במתאם (hebrewNumeral) אינו כולל את תיקוני הצורה של toHebrew (רע→ער, רצח→רחצ, שמד→שדמ), שחלים על מספרים 270–279, 298 ו-304')
m('hebgemg', r'\hebgemg{<מספר>}', 'קריאה לפונקציית Lua hebrew_gematria עם גרשיים', 'מספר באותיות עם גרשיים (א\', י"ב)',
  BOTH, 'פונקציית גימטריה עם גרשיים ותיקוני צורה', 'הומר', f'{B}:106-130, 1876; {R}:728-743', 'לא נבדק',
  'כנ"ל')

m('thepage', r'\thepage', 'buildLatexPreamble: נקבע לפי pageNumberStyle', 'תבנית מספר העמוד (אותיות / אותיות עם גרשיים / ספרות)',
  INFRA, 'page-num-format ו-gematria-geresh', 'נשמר', f'{B}:1878; {R}:438-444', 'נמדד ב-PDF')
m('thefootnote', r'\thefootnote', 'buildLatexPreamble: נקבע לפי footnoteGershayim', 'תבנית מספר הערת השוליים',
  INFRA, 'footnote-marker-style', 'נשמר', f'{B}:1879; {R}:409', 'לא נבדק', 'אין הערות שוליים בספר הישן')
m('@makefnmark', r'\@makefnmark', 'buildLatexPreamble: סימן ההערה בגוף לפי footnoteMarkStyle', 'עילית רגילה או בסוגריים',
  INFRA, 'footnote-marker-superscript', 'נשמר', f'{B}:1907; {R}:410', 'לא נבדק')
m('@makefntext', r'\@makefntext{<טקסט>}', 'buildLatexPreamble: תבנית טקסט ההערה', 'טקסט הערה בגודל footnoteFontSizePt',
  INFRA, 'footnote-body-size-pt', 'נשמר', f'{B}:1908-1913; {R}:413', 'לא נבדק')
m('footnoterule', r'\footnoterule', 'buildLatexPreamble: קו מפריד מעל ההערות לפי footnoteRuleWidthPct ו-footnoteRuleAlign',
  'קו ברוחב שיעור מרוחב הטור, 0.45pt, מיושר לימין או ממורכז',
  DRAW, 'footnote-separator-rule ברוחב ויישור לפי ההגדרות', 'הומר', f'{B}:1702-1703; {R}:416',
  'לא נבדק', 'רק ההחלטה "יש/אין קו" מועברת; הרוחב והיישור אינם מועברים (TT-RED-008)')
m('headrulewidth', r'\headrulewidth', 'buildHeaderFooterLatex: עובי קו הכותרת העליונה לפי headerStyle', 'קו מתחת לכותרת',
  INFRA, 'header-separator-line', 'הומר', f'{B}:1520; {R}:482', 'נמדד ב-PDF')
m('footrulewidth', r'\footrulewidth', 'buildHeaderFooterLatex: 0pt (אין קו בתחתית)', 'אין קו בתחתית העמוד',
  INFRA, 'אין מקבילה נדרשת', 'לא רלוונטי', f'{B}:1521', 'נמדד ב-PDF')
m('headsepdot', r'\headsepdot', 'buildLatexPreamble: מפריד בכותרת המינימליסטית', 'מעוין קטן עם רווחים בין שם הספר לשם ההלכה',
  DRAW, 'מפריד בכותרת העליונה בסגנון minimal', 'לא נבדק', f'{B}:1917; {R}:539-554', 'לא נבדק')
m('headornament', r'\headornament', 'buildLatexPreamble: מעוין הכותרת העליונה', 'מעוין בין שם הספר לשם ההלכה בכותרת',
  DRAW, 'מפריד בכותרת העליונה בסגנון classic_rule', 'הושמט', f'{B}:1918-1922; {R}:461-482', 'נמדד ב-PDF',
  'במתאם אין הגדרה למפריד בין רכיבי הכותרת')
m('headrulefill', r'\headrulefill', 'buildLatexPreamble: קו המתמתח בין שם ההלכה למספר העמוד', 'קו אופקי 0.95pt הממלא את הרווח בכותרת',
  DRAW, 'קו ממלא בין רכיבי הכותרת העליונה בסגנון classic_rule', 'הושמט', f'{B}:1416-1442, 1923; {R}:482', 'נמדד ב-PDF',
  "במתאם header-separator-line מוגדר 'none' דווקא לסגנון classic_rule, ולכן הקו שנמדד בספר הישן ב-y=55.69bp אין לו מקבילה מוצהרת")
m('bookTitleText', r'\bookTitleText', 'buildLatexPreamble: שם הספר (אחרי escapeLatex)', 'משמש בכותרת העליונה ובשער',
  INFRA, "book-name בכותרת העליונה ובשער", 'נשמר', f'{B}:1915; {R}:464', 'נמדד ב-PDF')
m('currentHalacha', r'\currentHalacha{<שם>}', 'buildLatexPreamble + main: שם ההלכה הרצה בכותרת העליונה; מתאפס לפני כל חלק ומוחלף בתוכן העניינים ובמפתח',
  'שם ההלכה בכותרת העליונה (10.5pt)', INFRA, "מקור h2 במרכז הכותרת", 'הומר', f'{B}:1916, 1986, 1996, 2412, 2493; {R}:465, 468',
  'נבדק בקוד',
  "לא נבדק אם h2 במנוע פירושו שם ההלכה (מדרגה 3) או כותרת הסימן (מדרגה 2); אם זו האחרונה, תוצג שאלה ארוכה בכותרת העליונה")
m('bookPageNoteText', r'\bookPageNoteText', 'buildLatexPreamble: הערת תחתית קבועה לפי pageNote ו-showPageNote', 'טקסט קטן בתחתית העמוד',
  INFRA, 'הערת תחתית עמוד', 'הושמט', f'{B}:1925; {R}:349-559', 'לא נבדק', 'pageNote ו-showPageNote אינם נקראים במתאם')
m('bookCopyrightText', r'\bookCopyrightText', 'buildLatexPreamble: שורת זכויות לפי copyrightText ו-showCopyrightFooter', 'טקסט קטן בתחתית העמוד',
  INFRA, 'שורת זכויות בתחתית העמוד', 'הומר', f'{B}:1926; {R}:597', 'לא נבדק',
  'במתאם הטקסט נשלח כשורת מטא-נתונים "שמירת זכויות - …" ולא כשורת תחתית עמוד')
m('columnseprulecolor', r'\columnseprulecolor', 'buildLatexPreamble: צבע קו הפרדת הטורים (שחור 35%)', 'צבע הקו בין הטורים',
  DRAW, 'קו הפרדה בין טורים בעובי columnRuleWidthPt', 'הושמט', f'{B}:1882; {R}:349-559', 'לא נבדק',
  'columnRuleWidthPt אינו נקרא במתאם (TT-RED-008)')
m('tocfront', r'\tocfront{<כותרת>}{front:<מספר>}', 'main: רשומת פריט פתיחה בתוכן העניינים', 'רשומה מודגשת 11.5pt עם נקודות מובילות ומספר עמוד',
  FLOW, 'רשומת תוכן עבור פריט פתיחה', 'הומר', f'{B}:2033-2036; {R}:486-508', 'לא נבדק',
  'תוכן העניינים ב-RED נבנה מהכותרות במנוע ולא מהשורות האלה')
m('tocpart', r'\tocpart{<שם חלק>}', 'main: רשומת חלק בתוכן העניינים', 'רשומה ממורכזת מודגשת 13.5pt בגופן הכותרות',
  FLOW, 'רשומת תוכן עבור חלק', 'הומר', f'{B}:2038-2041; {R}:486-508', 'נמדד ב-PDF')
m('tochalacha', r'\tochalacha{<שם הלכה>}{hal:<מספר>}', 'main: רשומת הלכה בתוכן העניינים', 'רשומת הלכה עם מספר עמוד',
  FLOW, 'רשומת תוכן עבור הלכה', 'הומר', f'{B}:2043-2045; {R}:486-508', 'נמדד ב-PDF')
m('tocsiman', r'\tocsiman{<מספר>}{<כותרת>}{sim:<מספר>}', 'main: רשומת סימן בתוכן העניינים עם tocTitle הקצר', 'רשומה עם כניסה של 1em, מספר מודגש, נקודות מובילות ומספר עמוד',
  FLOW, 'רשומת תוכן עבור סימן עם כותרת קצרה (tocTitle) ומספר עמוד',
  'הומר', f'{B}:2047-2051; {R}:379, 656', 'נמדד ב-PDF',
  'במתאם טקסט הכותרת מדרגה 2 הוא השאלה המלאה; אם המנוע בונה ממנה את תוכן העניינים, רשומות הסימנים יהיו ארוכות ולא ישתמשו ב-tocTitle')

m('chalonbox', r'\chalonbox', 'newsavebox: תיבת מילת הפתיחה לחלון (למדידת רוחבה ולהדפסתה)', 'אין אפקט ישיר',
  INFRA, 'חלק ממנגנון החלון', 'לא רלוונטי', f'{B}:1959', 'לא נבדק')
m('simanmeasurebox', r'\simanmeasurebox', 'newsavebox: תיבת מדידת בלוק השאלה לצורך needspace', 'אין אפקט ישיר',
  INFRA, 'חלק ממנגנון שמירת השאלה עם התשובה', 'לא רלוונטי', f'{B}:1569', 'לא נבדק')
m('siman', r'\value{siman}', 'newcounter: מונה הסימנים, מועלה בכל \\simanheader', 'מספר הסימן הסידורי בגימטריה',
  INFRA, 'מונה סימנים במנוע', 'נשמר', f'{B}:1568; {R}:429-435', 'נמדד ב-PDF')
m('torah@fncnt', r'\torah@fncnt', 'newcount: מונה פנימי של הערות', 'אין אפקט ישיר',
  INFRA, 'אין צורך', 'לא רלוונטי', 'audit/LEGACY_MACRO_INVENTORY.csv (definition_head_main)', 'לא נבדק')
m('torah@poscnt', r'\torah@poscnt', 'newcount: מונה פנימי של מיקומי הערות שול', 'אין אפקט ישיר',
  INFRA, 'אין צורך', 'לא רלוונטי', 'audit/LEGACY_MACRO_INVENTORY.csv (definition_head_main)', 'לא נבדק')
m('torah@curid', r'\torah@curid', 'מזהה פנימי לרישום מיקומי הערות השול בקובץ ה-aux', 'אין אפקט ישיר',
  INFRA, 'אין צורך', 'לא רלוונטי', 'audit/LEGACY_MACRO_INVENTORY.csv (definition_head_main)', 'לא נבדק')
m('string', r'\string', 'פקודת TeX: מדפיסה את שם הפקודה כטקסט (בכתיבה לקובץ ה-aux)', 'אין אפקט ישיר',
  INFRA, 'אין צורך', 'לא רלוונטי', 'audit/LEGACY_MACRO_INVENTORY.csv (definition_head_main)', 'לא נבדק')
m('hebrew_gematria', r'directlua{hebrew_gematria(n, gershayim)}', 'פונקציית Lua בקדם-המסמך שממירה מספר לאותיות',
  'אותיות גימטריה', INFRA, 'hebrewNumeral במתאם', 'הומר', f'{B}:1820-1874; {R}:728-743', 'לא נבדק',
  'ראה הערה אצל hebgem')
m('babelfont-family rm', r'\babelfont{rm}[Path=./fonts/, Script=Hebrew, Renderer=HarfBuzz, BoldFont=<קובץ>]{<קובץ>}',
  'buildFontSpecCommand: בוחר קובץ גופן לפי fontName (התאמת תת-מחרוזת, ttf או otf) וקובץ מודגש לפי "Bold" בשם',
  'גופן הגוף והגופן המודגש של כל הספר, עם עיצוב הרפבאז עבור עברית',
  INFRA, 'TorahBody ו-TorahBold', 'הומר', f'{B}:258-289; {R}:211-259', 'נמדד ב-PDF',
  "במתאם נבחרים קבצי ttf בלבד; בספר הישן הקבצים הם FbwLivorna (1).otf ו-FbwLivornaBold (1).otf")
m('newif showpageborder', r'\newif\ifshowpageborder', 'buildLatexPreamble: מתג מסגרת העמוד', 'אין אפקט ישיר',
  INFRA, 'מסגרת עמוד לפי pageBorderStyle', 'לא רלוונטי', f'{B}:1756', 'לא נבדק')
m('showpageborderfalse', r'\showpageborderfalse', 'main: מכבה את מסגרת העמוד בשער ובעמוד הריק', 'אין מסגרת בעמוד השער',
  INFRA, 'מסגרת עמוד לא מודפסת בשער', 'הומר', f'{B}:1756; {R}:867', 'נמדד ב-PDF')
m('showpagebordertrue', r'\showpagebordertrue', 'main: מפעיל את מסגרת העמוד בגוף הספר', 'מסגרת סביב דפי הגוף',
  INFRA, 'מסגרת עמוד בגוף', 'הומר', f'{B}:1756; {R}:864-875', 'לא נבדק', 'בספר הישן pageBorderStyle = none, ולכן אין מסגרת מודפסת')
