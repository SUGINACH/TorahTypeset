// src/engine/layout/headings-escort.js — החלטת מצב כותרות + ליווי (S5.1; נרשם S4)
// heading-{0..7}-mode: full-width | regular | side-note | new-page | sub-shaar (D-07)
'use strict';

/**
 * המרת mode של כותרת להחלטת פריסה מבנית. מרכז locus אחד — אסור לפצל אתר החלטה (D-09).
 * @returns {{fullWidth:boolean, forcePageBreak:boolean, asSideNote:boolean}}
 */
function headingLayoutDecision(level, settings) {
  const mode = settings[`heading-${level}-mode`] || (level === 7 ? 'side-note' : 'regular');
  return {
    fullWidth: mode === 'full-width' && level >= 1, // H0 always full width anyway (PT rules)
    // **D-07 (X-14 / H-1):** «שער משנה נפרד» — הכותרת פותחת עמוד חדש, ושער משנה לפניו
    forcePageBreak: mode === 'new-page' || mode === 'sub-shaar',
    subShaar: mode === 'sub-shaar',
    // **D-181 (E-07-H7-INLINE):** ברירת המחדל של H7 נשארת 'side-note' (BRZ);
    // בחירה מפורשת ב-'regular' (או מצב אחר) מציבה את H7 ככותרת בתוך הטור.
    asSideNote: mode === 'side-note' && mode !== 'sub-shaar',
  };
}

/**
 * עיבוד מקדים של רשימת בלוקים: דגלי זרימה לפני DP (לא אחרי — lesson V23 "post-hoc flags").
 * ממיר mode → flags על הבלוק עצמו, כך ש‑dp-planner קורא דגלים בלבד.
 */
function applyHeadingModes(blocks, settings) {
  for (const b of blocks) {
    if (b.kind !== 'heading') continue;
    const d = headingLayoutDecision(b.level, settings);
    b.fullWidth = d.fullWidth || b.level === 0;
    b.forcePageBreakBefore = d.forcePageBreak;
    b.subShaar = d.subShaar;
    b.asSideNote = d.asSideNote;
    // **TorahTypeset 2.0.0RED (שלב 8 — פתיחת H2 בזרימה):** במצב 'in-flow' כותרת
    // ה-H2 היא פס חוצה-טורים בזרימה — רוחב מלא ובלי הפסקת-עמוד כפויה (העמוד
    // החדש נקבע במתכנן לפי המקום, כמו \needspace של המקור). מצבי 'sub-shaar'
    // ו-'side-note' שומרים את משמעותם.
    if (b.level === 2 && String(settings['h2-opening-mode']) === 'in-flow' && !d.subShaar && !d.asSideNote) {
      b.fullWidth = true;
      b.forcePageBreakBefore = false;
    }
  }
  return blocks;
}

module.exports = { headingLayoutDecision, applyHeadingModes };
