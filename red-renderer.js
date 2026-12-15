// red-renderer.js — TorahTypeset 2.0.0RED
// מנוע העימוד החדש: Tora_Book_Typesetter_Red_Work_2 (מנוע RED) במקום LuaLaTeX/MiKTeX.
// מודול זה ממפה את config.json + המבנה המוכן של build.js אל:
//   1) מפרט גאומטריה (global.__TORAH_GEOMETRY_SPEC) — לפני טעינת המנוע.
//   2) מפרט שערים (global.__TORAH_SHAAR_SPEC).
//   3) הגדרות מנוע RED — ערכים מפורשים מהתצורה בלבד (ברירות המחדל של RED אינן
//      משפיעות על התוצאה — החלטת משתמש מפורשת).
//   4) טקסט מקור בפורמט המנוע (כותרות 0-7, טווחי גופן, תוויות הערות).
//   5) עימוד דו-שלבי (מפתח עניינים עם מספרי עמודים) + עיטורי המשך (תיבת שאלה,
//      מסגרות, עיטורי סיום) + ייצוא PDF.
'use strict';

const fs = require('fs');
const path = require('path');

const ROOT = __dirname;
const FONTS_DIR = path.join(ROOT, 'fonts');

// ---------- קבועים ----------
const FN_OPEN = '\u27E6';  // ⟦ — תוחם הערת שוליים פרטי (אינו מופיע בתוכן)
const FN_CLOSE = '\u27E7'; // ⟧
const CM_TO_PX = 96 / 2.54;
const PT_TO_PX = 96 / 72;

function clampNum(v, min, max, fb) {
  const n = parseFloat(v);
  return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : fb;
}

// ---------- ממדי עמוד (זהה ל-build.js) ----------
function getActivePageDimensions(config) {
  const presets = {
    b5_jis: { wCm: 18.2, hCm: 25.7, inner: 2.6, outer: 2.4, top: 2.6, bottom: 2.4 },
    torah_17x24: { wCm: 17.0, hCm: 24.0, inner: 2.2, outer: 1.6, top: 2.1, bottom: 2.0 },
    a5: { wCm: 14.8, hCm: 21.0, inner: 1.9, outer: 1.5, top: 1.9, bottom: 1.8 },
    a4: { wCm: 21.0, hCm: 29.7, inner: 2.5, outer: 2.2, top: 2.4, bottom: 2.3 },
    custom: {
      wCm: clampNum(config.customPageWidthCm, 10, 30, 18.2),
      hCm: clampNum(config.customPageHeightCm, 14, 40, 25.7),
      inner: 2.2, outer: 1.8, top: 2.2, bottom: 2.0,
    },
  };
  const base = presets[config.pageSize] || presets.b5_jis;
  if (config.customMargins) {
    return {
      wCm: base.wCm, hCm: base.hCm,
      inner: clampNum(config.marginInnerCm, 0.8, 5.0, base.inner),
      outer: clampNum(config.marginOuterCm, 0.8, 5.0, base.outer),
      top: clampNum(config.marginTopCm, 0.8, 5.0, base.top),
      bottom: clampNum(config.marginBottomCm, 0.8, 5.0, base.bottom),
    };
  }
  return base;
}

// ---------- 1) מפרט גאומטריה מ-config.json ----------
function configToGeometrySpec(config) {
  const dims = getActivePageDimensions(config);
  const pageW = dims.wCm * CM_TO_PX;
  const pageH = dims.hCm * CM_TO_PX;
  const inner = dims.inner * CM_TO_PX;
  const outer = dims.outer * CM_TO_PX;
  const top = dims.top * CM_TO_PX;
  const bottom = dims.bottom * CM_TO_PX;

  const baseSize = parseFloat(config.fontSize) || 12;
  const lineH = baseSize * (parseFloat(config.lineSpacingFactor) || 1.36) * PT_TO_PX;

  const flowTop = top + 4;
  const flowBottom = pageH - bottom;
  const headerBaseline = 56.17 * PT_TO_PX + (top - 2.6 * CM_TO_PX);
  const flowH = flowBottom - flowTop;

  const numCols = Number(config.columns) === 1 ? 1 : 2;
  const colSep = clampNum(config.columnSepCm, 0.1, 3.0, 0.65) * CM_TO_PX;
  const contentW = pageW - inner - outer;

  let colW, colRX, colLX, singleW, marginW;
  if (numCols === 2) {
    colW = (contentW - colSep) / 2;
    colRX = pageW - inner - colW; // עמודה ימנית (ראשונה ב-RTL)
    colLX = outer;
    singleW = contentW;
  } else {
    colW = contentW; colRX = outer; colLX = outer; singleW = contentW;
  }

  // הערות צד (sectionNotesMode=margin) — רוחב תיבת הצד 1.6 ס"מ כמו torahsidemark
  const secNotePt = clampNum(config.sectionNoteFontSizePt, 5, 11, 7.5);
  marginW = Math.min(1.6 * CM_TO_PX, outer - 14);

  const fnFontPt = parseFloat(config.footnoteFontSizePt) || 8.5;
  const fnPitch = fnFontPt * 1.28 * PT_TO_PX;
  const partPt = clampNum(config.partFontSizePt, 13, 28, 19);
  const halPt = clampNum(config.halachaFontSizePt, 12, 24, 17.5);
  const simanStyle = config.simanHeaderStyle || 'classic';
  const simanPt = simanStyle === 'classic' ? 13.5 : 14;
  const qLabelPt = 12.5;
  const titlePt = clampNum(config.titleFontSizePt, 22, 48, 36);

  // ---- עוגני אזור פתיחת הסימן (sign-open) ----
  // סדר האלמנטים כמו \simanheader: פס "סימן" -> (תווית שאלה) -> תיבת השאלה -> (תווית תשובה)
  const simanBandY = flowTop + 6;
  const simanBandH = Math.max(18, Math.round(simanPt * PT_TO_PX * 1.35));
  const qLabelH = 22;   // שורת תווית "שאלה:" 12.5pt + ריווח
  const boxPadTop = 11; // fboxsep 8pt
  const h2TitleY = simanBandY + simanBandH + 8 + qLabelH + 6 + boxPadTop;
  const h2TitlePitch = Math.max(lineH, 18);
  const boxPadBottom = 11;
  const aLabelH = 20;
  const h2AreaH = (h2TitleY - flowTop) + 2 * h2TitlePitch + boxPadBottom + 20 + aLabelH + 6;
  const h2SpanDelta = Math.round(simanBandH * 0.4);

  const tocBodyPt = 11.5;
  const tocTitleBlockH = 60;
  const tocFirstTop = flowTop + tocTitleBlockH;
  const tocContTop = flowTop - 3;
  const tocStretchBottom = flowBottom;

  return {
    geo: {
      PAGE_W: r2(pageW), PAGE_H: r2(pageH),
      COL_W: r2(colW),
      COL_R_X: r2(colRX), COL_L_X: r2(colLX),
      MARGIN_R_X: r2(colRX + colW + 4), MARGIN_L_X: r2(Math.max(6, colLX - marginW - 4)), MARGIN_W: r2(marginW),
      FLOW_TOP: r2(flowTop),
      FLOW_H: r2(flowH),
      LINE_H: r2(lineH),
      H2_SPACER: 0,
      HEADER_BASELINE: r2(headerBaseline),
      FOLIO_BASELINE: r2(pageH - Math.max(30, bottom * 0.45)),
      FN_AREA_TOP: r2(flowBottom - 60),
      FN_PITCH: r2(fnPitch),
      TOC_NUM_X: r2(outer - 26 > 8 ? outer - 26 : 22),
      TOC_TITLE_X1: r2(pageW - (outer - 26 > 8 ? outer - 26 : 22)),
      TOC_STAIR: 8,
      MN_PITCH: r2(secNotePt * 1.2 * PT_TO_PX),
    },
    flowBottom: r2(flowBottom),
    h2AreaH: r2(h2AreaH),
    h2SpanAreaH: r2(h2AreaH - h2SpanDelta),
    h2SimanY: r2(simanBandY),
    h2SimanYSpan: r2(simanBandY - h2SpanDelta),
    h2TitleY: r2(h2TitleY),
    h2TitleYSpan: r2(h2TitleY - h2SpanDelta),
    h2TitlePitch: r2(h2TitlePitch),
    // Legacy-measured side-slot centers are 170.2px from the B5 page center.
    // Store as a width ratio so the anchor scales with other configured page sizes.
    hdrSideSlotOffset: r2(pageW * (170.2 / (515.91 * PT_TO_PX))),
    h0AreaH: r2(74),
    singleW: r2(singleW),
    // רוחב שבירת השאלה כמו במקור: \begin{minipage}{0.82\textwidth} (side_bar: 0.80)
    titleWPct: (config.questionBoxStyle === 'side_bar') ? 0.80 : 0.82,
    h0LineH: r2(18.5 * 1.34 * PT_TO_PX),
    h0TitleY: r2(flowTop + 14),
    tocTitleBlockH, tocFirstTop: r2(tocFirstTop), tocContTop: r2(tocContTop), tocStretchBottom: r2(tocStretchBottom),
    tocStreamX1: r2(pageW - 36),
    tocStreamPitch: r2(tocBodyPt * 1.3 * PT_TO_PX),
    tocStreamBlockMargin: 24,
    tocStreamRowH: { 1: 46, 2: 42 },
    tocStreamTitlePitch: 24,
    tocStreamPipePt: 9,
    szCore: {
      body: baseSize,
      h0Title: 18.5, h0Body: baseSize,
      h2: baseSize, siman: simanPt, h3: halPt,
      h4: 12.5, h5: r2(baseSize * 1.08), h6: r2(baseSize * 0.84),
      parenDelta: -r2(baseSize * (1 - clampNum(config.parenScale, 0.7, 1.05, 0.85))),
      fnBody: fnFontPt, fnMarker: 8, marginNote: secNotePt, folio: 10.5,
      hdrR: 11.5, hdrC: 10.5, hdrL: 11.5, divider: 6.75,
      tocNum: 10.5, tocTitle: 18,
      tocLevel: { 1: 13.5, 2: tocBodyPt, 3: tocBodyPt, 4: 10, 5: 9.5, 6: 9, 7: 8.8 }
    },
  };
}

function r2(v) { return Math.round(v * 100) / 100; }

// ---------- 2) מפרט שערים ----------
function configToShaarSpec(config) {
  const dims = getActivePageDimensions(config);
  const pageH = dims.hCm * CM_TO_PX;
  const titlePt = clampNum(config.titleFontSizePt, 22, 48, 36);
  const topLabel = String(config.titleTopLabel != null ? config.titleTopLabel : '').trim();
  const authorPrefix = String(config.titleAuthorPrefix != null ? config.titleAuthorPrefix : '').trim();
  const subtitle = String(config.subtitle || '').trim();
  const pageScaleY = pageH / 728.5;
  const baselinePxTopLabel = r2(241.73 * pageScaleY);
  const baselinePxTitle = r2(276.60 * pageScaleY);
  const baselinePxSubtitle = r2(307.03 * pageScaleY);
  const baselinePxPrefix = r2(448.12 * pageScaleY);
  const baselinePxAuthor = r2(474.30 * pageScaleY);
  const partPt = clampNum(config.partFontSizePt, 13, 28, 19);
  return {
    main: {
      topLabel, title: String(config.bookTitle || '').trim(), titleSizePt: titlePt,
      subtitle, subtitleSizePt: 15,
      prefix: authorPrefix, prefixSizePt: 13,
      author: String(config.author || '').trim(), authorSizePt: 16,
      baselinePxTopLabel, baselinePxTitle, baselinePxSubtitle,
      baselinePxPrefix, baselinePxAuthor,
      titleFont: 'TorahBold', labelFont: 'TorahBody', subtitleFont: 'TorahBody',
      prefixFont: 'TorahBody', authorFont: 'TorahBold',
    },
    part: {
      titleSizePt: partPt, titleY: r2(pageH * 0.38),
      subSizePt: r2(partPt * 0.7), subY: r2(pageH * 0.46),
      font: 'TorahBold', subFont: 'TorahBody',
    },
  };
}

// ---------- 3) רישום גופנים ----------
/**
 * The PDF subsetter requires TrueType outlines (glyf/loca). Accept .ttf and
 * TrueType-flavoured .otf files, but never route CFF/CFF2-only OTFs into it.
 * This lets the archived Fontbit Livorna OTF pair be used as the exact source
 * font while retaining TTF fallback for families without compatible OTFs.
 */
function hasTrueTypeOutlines(file) {
  let bytes;
  try { bytes = fs.readFileSync(path.join(FONTS_DIR, file)); } catch (_) { return false; }
  if (!bytes || bytes.length < 12) return false;
  const sfntVersion = bytes.readUInt32BE(0);
  if (sfntVersion !== 0x00010000 && sfntVersion !== 0x4F54544F) return false;
  const count = bytes.readUInt16BE(4);
  if (!count || count > 256 || 12 + count * 16 > bytes.length) return false;
  let hasGlyf = false, hasLoca = false;
  for (let i = 0; i < count; i++) {
    const p = 12 + i * 16;
    const tag = bytes.toString('ascii', p, p + 4);
    if (tag === 'glyf') hasGlyf = true;
    else if (tag === 'loca') hasLoca = true;
  }
  return hasGlyf && hasLoca;
}

function resolveFontPair(config) {
  const mainName = String(config.fontName || 'Livorna').trim() || 'Livorna';
  const headName = String(config.headingFontName || '').trim();
  // Prefer compatible OpenType files over reduced TTF copies when both match.
  // Stable sorting avoids OS/filesystem enumeration order changing font choice.
  const files = fs.readdirSync(FONTS_DIR)
    .filter(f => /\.(?:ttf|otf)$/i.test(f) && hasTrueTypeOutlines(f))
    .sort((a, b) => {
      const extA = /\.otf$/i.test(a) ? 0 : 1;
      const extB = /\.otf$/i.test(b) ? 0 : 1;
      if (extA !== extB) return extA - extB;
      return a < b ? -1 : (a > b ? 1 : 0);
    });
  const pickPair = (base) => {
    const baseClean = base.replace(/(regular|bold|light|black)$/i, '').trim() || base;
    let matching = files.filter(f => f.toLowerCase().includes(baseClean.toLowerCase()));
    if (!matching.length) matching = files.filter(f => f.toLowerCase().includes('livorna'));
    if (!matching.length) matching = files.slice(0, 2);
    const bold = matching.find(f => /bold|bd|heavy|black|\bb\b/i.test(f));
    const reg = matching.find(f => f !== bold && !/italic|oblique/i.test(f)) || matching[0] || files[0];
    return { reg: bold ? reg : (matching[0] || files[0]), bold: bold || reg };
  };
  const body = pickPair(mainName);
  const head = headName && headName.toLowerCase() !== mainName.toLowerCase() ? pickPair(headName) : body;
  return { body, head };
}

function registerTorahFonts(engine, pair) {
  const { registerFont } = engine;
  const fams = {};
  const load = (name, file) => {
    const bytes = fs.readFileSync(path.join(FONTS_DIR, file));
    // Register through font-resolver (which also feeds measure-api): measureItem resolves
    // families by alias via font-resolver; registering only in measure-api made every word
    // fall back to the coarse table approximation (~40% too wide), inflating line widths.
    const fontResolver = require('./red-engine/typography/font-resolver');
    const res = fontResolver.registerFont(name, bytes, { face: name, source: file });
    if (!res.ok) throw new Error(`רישום גופן נכשל (${name}/${file}): ${res.error}`);
    fams[name] = file;
    return file;
  };
  // זיהוי קובץ בולד לפי הרגיל (LivornaRegular.ttf -> LivornaBold.ttf)
  let boldFile = pair.body.bold;
  if (!boldFile || boldFile === pair.body.reg) {
    const guess = pair.body.reg.replace(/regular/i, 'Bold');
    boldFile = files_has(guess) ? guess : pair.body.reg;
  }
  let headFile = pair.head.reg;
  load('TorahBody', pair.body.reg);
  load('TorahBold', boldFile);
  if (headFile && headFile !== pair.body.reg) {
    const guess = headFile.replace(/regular/i, 'Bold');
    load('TorahHead', headFile);
    load('TorahHeadBold', files_has(guess) ? guess : headFile);
  }
  return {
    families: fams,
    bodyFont: 'TorahBody',
    boldFont: 'TorahBold',
    headFont: headFile && headFile !== pair.body.reg ? 'TorahHead' : 'TorahBody',
    headBoldFont: headFile && headFile !== pair.body.reg ? 'TorahHeadBold' : 'TorahBold',
  };
}
function files_has(f) { try { return fs.statSync(path.join(FONTS_DIR, f)).isFile(); } catch (e) { return false; } }

// ---------- 4) הפיכת LaTeX (מ-build.js) חזרה לרצף RED ----------
// ה-LaTeX נוצר ממקור נקי עם escapeLatex/styleParensInLatex/textbf/tparen/footnote — הפיכה מלאה.
function parseBalanced(s, i, open) {
  // i מצביע אחרי ה'{'. מחזיר {body, next} — תוכן הסוגריים המאוזן והאינדקס אחרי '}'
  let depth = 1, j = i;
  while (j < s.length && depth > 0) {
    if (s[j] === '\\' && j + 1 < s.length) { j += 2; continue; }
    if (s[j] === '{') depth++;
    else if (s[j] === '}') depth--;
    j++;
  }
  return { body: s.slice(i, depth === 0 ? j - 1 : j), next: j };
}

function unescapeLatexChars(s) {
  return String(s)
    .replace(/\\textbackslash\{\}/g, '\\')
    .replace(/\\textasciicircum\{\}/g, '^')
    .replace(/\\textasciitilde\{\}/g, '~')
    .replace(/\\([#$%&_{}])/g, '$1');
}

/** המרת שרשרת LaTeX לשורת מקור RED (טווחי גופן + תוויות הערות). */
function latexToRedLine(latex, opts = {}) {
  const boldFamily = opts.boldFont || 'TorahBold';
  let out = '';
  let i = 0;
  const s = String(latex || '');
  while (i < s.length) {
    if (s.startsWith('\\textbackslash{}', i)) { out += '\\'; i += 15; continue; }
    if (s.startsWith('\\textasciicircum{}', i)) { out += '^'; i += 18; continue; }
    if (s.startsWith('\\textasciitilde{}', i)) { out += '~'; i += 17; continue; }
    if (s.startsWith('\\textbf{', i)) {
      const { body, next } = parseBalanced(s, i + 8, '{');
      const inner = latexToRedLine(body, { ...opts, raw: true });
      out += `<${boldFamily}>${inner}</>`;
      i = next; continue;
    }
    if (s.startsWith('\\tparen{', i)) {
      const { body, next } = parseBalanced(s, i + 8, '{');
      out += latexToRedLine(body, { ...opts, raw: true });
      i = next; continue;
    }
    if (s.startsWith('\\footnote{', i) || s.startsWith('\\torahfn{', i)) {
      const at = i + (s.startsWith('\\footnote{', i) ? 10 : 9);
      const { body, next } = parseBalanced(s, at, '{');
      const inner = latexToRedLine(body, { ...opts, raw: true });
      out += FN_OPEN + inner + FN_CLOSE;
      i = next; continue;
    }
    if (s.startsWith('\\textit{', i) || s.startsWith('\\emph{', i) || s.startsWith('\\textsl{', i)) {
      const at = i + 8;
      const { body, next } = parseBalanced(s, at, '{');
      out += latexToRedLine(body, { ...opts, raw: true });
      i = next; continue;
    }
    if (s.startsWith('\\label{', i) || s.startsWith('\\pageref{', i) || s.startsWith('\\ref{', i)) {
      const at = s.indexOf('{', i) + 1;
      const { next } = parseBalanced(s, at, '{');
      i = next; continue; // עוגנים אינם טקסט
    }
    if (s[i] === '\\') {
      const nextCh = i + 1 < s.length ? s[i + 1] : '';
      if ('#$%&_{}'.includes(nextCh)) { out += nextCh; i += 2; continue; }
      i += 2; continue; // פקודה לא מוכרת — דילוג שמרני
    }
    out += s[i]; i++;
  }
  if (opts.raw) return out; // בתוך טווח — כבר ללא תוויות
  // ניקוי: מרקאפי פונקציה שנותרו, סוגריים כפולים, רווחים
  return out
    .replace(/\[\[Q\d+\]\]/g, '')
    .replace(/\(\s+/g, '(').replace(/\s+\)/g, ')')
    .replace(/\s+/g, ' ')
    .trim();
}

/** טקסט נקי (ללא טווחים ותוויות) — לכותרות. */
function latexToPlain(latex) {
  return latexToRedLine(latex)
    .replace(/<[^>]*>/g, '')
    .replace(/[\u27E6\u27E7]/g, '')
    .replace(/\s+/g, ' ').trim();
}

// ---------- 5) מיפוי config.json -> הגדרות מנוע RED ----------
function configToRedSettings(config, fonts, geoSpec) {
  const baseSize = parseFloat(config.fontSize) || 12;
  const halPt = clampNum(config.halachaFontSizePt, 12, 24, 17.5);
  const partPt = clampNum(config.partFontSizePt, 13, 28, 19);
  const simanStyle = config.simanHeaderStyle || 'classic';
  const headerStyle = config.headerStyle || 'classic_rule';
  const pageStyle = config.pageNumberStyle || 'hebrew';
  const numInHeader = (config.pageNumberPosition || 'header') === 'header';
  const qStyle = config.questionBoxStyle || 'classic';
  const windowOn = config.windowStyle !== false;

  const H = (fontFamily, sizePt) => ({ 'heading-font': fontFamily, 'heading-size-pt': sizePt });
  const s = {
    // מדידה + גופן
    'measure-impl': 'font-metrics',
    'body-font': fonts.bodyFont,
    'body-font-size-pt': baseSize,
    'body-line-height': parseFloat(config.lineSpacingFactor) || 1.36,
    // Source-specific vertical spacing: do not substitute RED's generic 2%-of-leading gap.
    'torah-spacing-profile': true,
    'torah-body-paragraph-gap-em': clampNum(config.paragraphGapEm, 0, 2, 0.48),
    'torah-front-paragraph-gap-em': 0.52,
    'torah-prose-paragraph-gap-em': 0.5,
    'torah-subhead-gap-em': 0.85,
    'torah-inline-tag-gap-em': 0.55,
    'torah-inline-tag-follow-gap-em': clampNum(config.paragraphGapEm, 0, 2, 0.48),
    'torah-h3-gap-em': 0.5,
    'torah-h3-follow-gap-em': 0.35,
    'body-color': '#000000',
    'paren-font': '',
    'paren-style-scale': clampNum(config.parenScale, 0.7, 1.05, 0.85),
    // שורה אחרונה בפסקה: centerLastLine ⇒ מרוכזת (במקור: \parfillskip + leftskip/rightskip
    // של 0.5fil); בלי centerLastLine ⇒ צמודה לימין (ברירת המחדל של פסקת RTL ב-LaTeX),
    // ולא מתוחה לכל הרוחב ('stretch') כפי שהומר עד עתה (פגם TT-RED).
    'body-last-line-align': config.centerLastLine !== false ? 'center' : 'right',

    // כותרות: 0=פתיחות, 1=חלקים (שער-משנה), 2=סימנים, 3=הלכות, 5=כותרות-משנה, 6=תגיות, 7=ציוני צד
    'heading-0-mode': 'new-page',
    'heading-0-font': fonts.headBoldFont,
    'heading-0-size-pt': 18.5,
    'heading-1-mode': 'sub-shaar',
    'heading-1-font': fonts.headBoldFont,
    'heading-1-size-pt': partPt,
    // **פתיחת סימן בזרימה (כמו \simanheader + \needspace במקור):** כותרת ה-H2
    // היא פס חוצה-טורים שנפתח בעמוד הנוכחי כשיש מקום, ולא עמוד חדש לכל סימן.
    // המרחקים סביב הפס מחושבים ב-h2InflowGaps לפי המדידה בספר הישן.
    'heading-2-mode': 'full-width',
    'h2-opening-mode': 'in-flow',
    // השאלה בגופן הגוף (כמו \bfseries בתוך המשפחה הראשית במקור — לא \torahheadingfont):
    // מודגש (shaded/framed/side_bar) או רגיל (questionBoxStyle=regular)
    'heading-2-font': qStyle === 'regular' ? fonts.bodyFont : fonts.boldFont,
    'heading-2-size-pt': baseSize,
    'heading-3-mode': 'full-width',
    'heading-3-font': fonts.headBoldFont,
    'heading-3-size-pt': halPt,
    'heading-4-mode': 'regular',
    'heading-4-font': fonts.headBoldFont,
    'heading-4-size-pt': 12.5,
    'heading-5-mode': 'regular',
    'heading-5-font': fonts.headBoldFont,
    'heading-5-size-pt': r2(baseSize * 1.08),
    'heading-6-mode': 'regular',
    'heading-6-font': fonts.headBoldFont,
    'heading-6-size-pt': r2(baseSize * 0.84),
    'heading-7-mode': 'side-note',

    // פותחת (מילה ראשונה מוגדלת)
    'first-word-mode': windowOn ? 'drop' : 'none',
    'first-word-length': 1,
    'first-word-size-em': clampNum(config.openerScale, 0.95, 1.6, 1.16),
    'first-word-font': fonts.boldFont,
    'first-word-align-cap-top': true,
    'first-word-threshold-lines': windowOn ? 4 : 2,

    // הערות שוליים (כמו \footnote)
    'note-placement-mode': 'footnotes',
    'footnotes-enabled': true,
    'fn-delim-open': FN_OPEN,
    'fn-delim-close': FN_CLOSE,
    'footnote-marker-style': (config.footnoteGershayim ? 'hebrew-geresh' : 'hebrew'),
    'footnote-marker-superscript': (config.footnoteMarkStyle || 'superscript') === 'superscript',
    'footnote-marker-body-size-pt': 8,
    'footnote-marker-list-size-pt': r2((parseFloat(config.footnoteFontSizePt) || 8.5) * 1.05),
    'footnote-body-size-pt': parseFloat(config.footnoteFontSizePt) || 8.5,
    'footnote-reset-policy': config.footnoteNumbering === 'per_siman' ? 'section' : 'continuous',
    'footnote-columns': 1,
    'footnote-separator-rule': (parseFloat(config.footnoteRuleWidthPct) || 35) > 0 ? 'regular' : 'none',
    'pdf-note-links': true,
    'fn-placement-mode': 'body-first',
    'fn-bar-max-height-px': Math.round(geoSpec.geo.FLOW_H * 0.4),

    // הערות צד (ציוני קטעים) — כמו \torahsidemark
    's-note-body-font': fonts.boldFont,
    's-note-body-color': '#000000',
    'f-note-body-font': fonts.bodyFont,
    'f-note-body-color': '#000000',
    'side-note-align': 'right',

    // סימנים
    'siman-enabled': true,
    'siman-reset-on-part': false,
    'siman-font': fonts.headBoldFont,
    'siman-size-pt': simanStyle === 'classic' ? 13.5 : 14,
    'siman-orn-kind': 'none',
    'torah-siman-prefix': (simanStyle === 'classic') ? '' : 'סימן ',
    'torah-siman-gershayim': true,

    // מספור עמודים
    'page-num-format': pageStyle === 'arabic' ? 'decimal' : 'hebrew',
    'gematria-geresh': pageStyle === 'hebrew_gershayim',
    'page-num-position': numInHeader ? 'in-header' : (config.pageNumberPosition === 'footer_outer' ? 'outer' : 'bottom-center'),
    'page-num-initial-value': 1,
    'page-num-start-idx': 0,
    'page-num-font': fonts.headBoldFont,
    'page-num-size-pt': 10.5,
    'count-shaar-pages': true,
    'count-shaar-back-pages': false,
    'count-shaar-sub-pages': true,
    'count-toc-pages': true,
    'count-blank-pages': true,
    'count-endnote-pages': true,
    'show-folio-shaar-main': false,
    'show-folio-shaar-sub': false,
    'show-folio-blank': false,
    'show-folio-toc': true,
    'odd-start-h0': Boolean(config.blankPageAfterTitle !== false),
    'odd-start-h1': false,
    'odd-start-h2': false,
    'odd-start-toc': false,

    // כותרות עליונות — ספר + הלכה רצה + מספר עמוד (כמו fancyhdr)
    'header-enabled': headerStyle !== 'none' && headerStyle !== 'minimal',
    'header-preset': 'custom',
    'header-verso-same-as-recto': false,
    'header-recto-right-source': 'book-name',
    'header-recto-center-source': 'h2',
    'header-recto-left-source': numInHeader ? 'page-num' : 'none',
    'header-verso-right-source': numInHeader ? 'page-num' : 'none',
    'header-verso-center-source': 'h2',
    'header-verso-left-source': 'book-name',
    'header-recto-right-size-pt': 11.5,
    'header-recto-center-size-pt': 10.5,
    'header-recto-left-size-pt': 11.5,
    'header-verso-right-size-pt': 11.5,
    'header-verso-center-size-pt': 10.5,
    'header-verso-left-size-pt': 11.5,
    'header-recto-right-font': fonts.headBoldFont,
    'header-recto-center-font': fonts.bodyFont,
    'header-recto-left-font': fonts.headBoldFont,
    'header-verso-right-font': fonts.headBoldFont,
    'header-verso-center-font': fonts.bodyFont,
    'header-verso-left-font': fonts.headBoldFont,
    'header-recto-right-width-pct': 22,
    'header-recto-center-width-pct': 53.13,
    'header-recto-left-width-pct': 24,
    'header-verso-right-width-pct': 24,
    'header-verso-center-width-pct': 53.13,
    'header-verso-left-width-pct': 22,
    'header-recto-right-align': 'right',
    'header-recto-center-align': 'right',
    'header-recto-left-align': 'left',
    'header-verso-right-align': 'right',
    'header-verso-center-align': 'left',
    'header-verso-left-align': 'left',
    'torah-classic-running-head': headerStyle === 'classic_rule',
    'header-separator-line': (headerStyle === 'underline' || headerStyle === 'centered_simple') ? 'black' : 'none',
    'header-opening-dedicated': false,

    // תוכן עניינים
    'toc-general-enabled': config.includeToc !== false,
    'toc-detail-enabled': false,
    'toc-level-0-show': true,
    'toc-level-1-show': true,
    'toc-level-2-show': true,
    'toc-level-3-show': true,
    'toc-level-4-show': false,
    'toc-level-5-show': false,
    'toc-level-6-show': false,
    'toc-level-3-inline': false,
    'toc-level-2-inline': false,
    'general-toc-count-numbering': false,
    'detailed-toc-count-numbering': false,
    'toc-title-font': fonts.headBoldFont,
    'toc-title-size-pt': 18,
    'toc-general-level-0-size-pt': 11.5,
    'toc-general-level-1-size-pt': 13.5,
    // Archived book.tex: \\tocsiman has no local fontsize and inherits
    // the active body font selected by \\settorahfont; only its gematria prefix is bold.
    'toc-general-level-2-size-pt': 12,
    'toc-general-level-3-size-pt': 11.5,
    'toc-general-level-0-font': fonts.headBoldFont,
    'toc-general-level-1-font': fonts.headBoldFont,
    'toc-general-level-2-font': fonts.bodyFont,
    // Legacy \tochalacha uses \textbf on the body family, not \torahheadingfont.
    'toc-general-level-3-font': fonts.boldFont,

    // שערים — הראשי מהמפרט; אחורי כבוי (כמו המקור: אין שער אחורי)
    'shaar-back-enabled': false,
    'show-shaar-sub': true,
    'shaar-main-enabled': true,
    'background-page-type': 'none',
    'theme-set-id': '',

    // איכות עימוד (מנוע RED — מנוע האיכות המקורי שלו)
    'aq-enabled': true,
    'balance-chapter-end': 'balance',
    'prevent-widows-top': config.preventWidows !== false ? 2 : 0,
    'prevent-widows-bottom': config.preventWidows !== false ? 2 : 0,
    'prevent-orphans-top': 2,
    'prevent-orphans-bottom': 2,

    // טווחי גופן inline — כמו \\textbf ב-LaTeX (מנוע RED דורש הצהרת סמנים)
    '_inline-font-markers': [
      { id: 'torah-bold', open: '<TorahBold>', close: '</>', family: fonts.boldFont },
    ],
    '_inline-font-families': [fonts.bodyFont, fonts.boldFont],

    // ייצוא
    'pdf-crop-marks': false,
    'export-bleed-mm': 0,
    'offline-guard': false,
    'trace-verbosity': 'off',
    'diagnostics-enabled': false,
  };

  if (headerStyle === 'centered_simple') {
    s['header-recto-right-source'] = 'none';
    s['header-recto-left-source'] = 'none';
    s['header-recto-center-source'] = numInHeader ? 'book-name' : 'book-name';
    s['header-verso-right-source'] = 'none';
    s['header-verso-left-source'] = 'none';
    s['header-verso-center-source'] = 'book-name';
    if (numInHeader) {
      s['header-recto-left-source'] = 'page-num';
      s['header-verso-right-source'] = 'page-num';
    }
  }
  if (headerStyle === 'minimal') {
    s['header-enabled'] = true;
    s['header-separator-line'] = 'none';
  }
  if (qStyle === 'classic' || qStyle === 'regular') {
    // אין תיבה — טקסט השאלה בלבד בפס ה-H2
  }
  return s;
}

// ---------- 6) בניית טקסט המקור RED ----------
// זיהוי כותרת-משנה — העתק נאמן של isSubheadPar מ-build.js (אותם כללים בדיוק)
function isSubheadPar(par) {
  if (par && par.explicitHeadingLevel >= 3 && par.explicitHeadingLevel <= 6) return true;
  if (par && par.hasFn) return false;
  const plain = (par && par.plain || '').trim();
  if (plain.length === 0) return false;
  const words = plain.split(/\s+/).filter(Boolean);
  const trimmedLatex = (par && par.latex || '').trim();
  const boldMatch = trimmedLatex.match(/^\\textbf\{([\s\S]+)\}[.:]?$/);
  const isAllBold = Boolean(boldMatch && boldMatch[1].indexOf('\\textbf{') === -1);
  if (isAllBold && words.length <= 9 && plain.length <= 65 && /[?!]$/.test(plain) === false) return true;
  if (/[!?:;]$/.test(plain)) return false;
  if (/\.$/.test(plain)) {
    const headRe = /^(דין|בדין|גדר|גדרי|סוגיא|הלכות|בענין|בעניין|איסור|חיוב|פטור)\s+/;
    return words.length <= 4 && plain.length <= 36 && headRe.test(plain);
  }
  if (words.length >= 1 && words.length <= 7 && plain.length <= 48) return true;
  return false;
}

// context: { config, frontItems, structured, indexMap, plan } — אותם המבנים של build.js
function sanitizeForRed(text) {
  return String(text || '')
    .replace(/[<>]/g, '')            // תווי טווח-גופן אינם חוקיים בתוכן
    .replace(/[\u27E6\u27E7]/g, '')  // תוחמי הערות פרטיים
    .replace(/\s+/g, ' ')
    .trim();
}

function buildRedSource(context, opts = {}) {
  const { config, frontItems, structured } = context;
  const L = [];
  L.push(`שם הספר - ${sanitizeForRed(config.bookTitle)}`);
  if (config.subtitle) L.push(`נושא - ${sanitizeForRed(config.subtitle)}`);
  if (config.author) L.push(`שם המחבר - ${sanitizeForRed(config.author)}`);
  if (config.showCopyrightFooter && config.copyrightText) L.push(`שמירת זכויות - ${sanitizeForRed(config.copyrightText)}`);

  const notesMode = config.sectionNotesMode || 'none';
  const isMarginMode = notesMode === 'margin';
  const isInlineMode = notesMode === 'inline';

  // ---- פתיחות (הסכמות ואחרי-תוכן) — כמו torahfrontsection + פסקאות פרוזה ----
  const haskamaItems = frontItems.filter(x => x.docType === 'haskama');
  const postTocFrontItems = frontItems.filter(x => x.docType !== 'haskama');
  const emitFront = (fi) => {
    const fTitle = fi.meta.tocTitle || fi.doc.extractedTitle || '';
    L.push('');
    L.push(`כותרת 0 - ${sanitizeForRed(fTitle)}`);
    const pars = fi.doc.bodyPars || fi.doc.answerPars || [];
    for (const p of pars) {
      if (isSubheadPar(p)) {
        const clean = latexToPlain(p.latex).replace(/\.$/, '').trim();
        if (clean) L.push(`כותרת 5 - ${sanitizeForRed(clean)}`);
        continue;
      }
      const line = latexToRedLine(p.latex);
      if (!line) continue;
      L.push(line);
    }
  };
  for (const fi of haskamaItems) emitFront(fi);

  // ---- גוף הספר: חלקים -> הלכות -> סימנים ----
  // החלק הראשון נפתח בשער-משנה שנושא גם את שם ההלכה הראשונה
  // ("כותרת 1 - <חלק> - <הלכה ראשונה>" — splitPartTitle מפצל במקף הראשון).
  const firstHalachaOfPart = new Map();
  for (const partObj of structured) {
    const first = partObj.halList[0];
    if (first) firstHalachaOfPart.set(partObj.pName, first.hName);
  }

  let firstPart = true;
  const halachaEmitted = new Set();
  for (const partObj of structured) {
    if (firstPart) {
      const firstHal = firstHalachaOfPart.get(partObj.pName) || '';
      L.push('');
      L.push(`כותרת 1 - ${sanitizeForRed(partObj.pName)}${firstHal ? ' - ' + sanitizeForRed(firstHal) : ''}`);
      halachaEmitted.add(partObj.pName + '|' + firstHal);
      firstPart = false;
    } else {
      L.push('');
      L.push(`כותרת 1 - ${sanitizeForRed(partObj.pName)}`);
    }
    for (const halObj of partObj.halList) {
      const halKey = partObj.pName + '|' + halObj.hName;
      if (!halachaEmitted.has(halKey)) {
        L.push(`כותרת 3 - ${sanitizeForRed(halObj.hName)}`);
        halachaEmitted.add(halKey);
      }
      for (const s of halObj.simanList) {
        const qLabel = String(config.questionLabel != null ? config.questionLabel : '').trim();
        const aLabel = String(config.answerLabel != null ? config.answerLabel : '').trim();
        const qText = sanitizeForRed(latexToPlain(s.doc.questionLatex || s.meta.tocTitle || ''));
        L.push(`כותרת 2 - ${qLabel && !/^שאלה/.test(qText) ? qLabel + ' ' : ''}${qText}`);
        if (aLabel) L.push(`כותרת 6 - ${sanitizeForRed(aLabel)}`);
        const secNotes = s.doc.sectionNotes || {};
        const pars = s.doc.answerPars || [];
        let charsSinceLastMarginNote = 999;
        for (let pIdx = 0; pIdx < pars.length; pIdx++) {
          const p = pars[pIdx];
          let noteText = p.manualNote || secNotes[pIdx] || '';
          if (isMarginMode && noteText && !p.manualNote && charsSinceLastMarginNote < 140) noteText = '';
          if (noteText) charsSinceLastMarginNote = 0;
          charsSinceLastMarginNote += (p.plain || '').length;
          if (noteText && isMarginMode) {
            L.push(`כותרת 7 - ${sanitizeForRed(noteText)}`);
          } else if (noteText && isInlineMode) {
            L.push(`כותרת 6 - ${sanitizeForRed(noteText)}`);
          }
          if (isSubheadPar(p)) {
            const clean = latexToPlain(p.latex).replace(/\.$/, '').trim();
            if (clean) L.push(`כותרת 5 - ${sanitizeForRed(clean)}`);
            continue;
          }
          L.push(latexToRedLine(p.latex));
        }
      }
    }
  }

  // ---- מפתח העניינים (דו-שלבי: עם simanPages מהמעבר הראשון) ----
  if (context.indexMap && context.indexMap.size > 0 && config.includeIndex !== false) {
    const simanPages = opts.simanPages || null; // Map<simanNum, folioText> מהמעבר הקודם
    const gemOf = (n) => hebrewNumeral(n);
    const norm = (s) => String(s).replace(/[ךםןףץ]/g, c => 'כמנפצ'.charAt('ךםןףץ'.indexOf(c))).trim();
    const sortedTerms = [...context.indexMap.keys()].sort((a, b) => norm(a).localeCompare(norm(b), 'he'));
    L.push('');
    L.push('כותרת 0 - מפתח העניינים');
    L.push('לפי סדר האלף-בית');
    let lastLetter = '';
    for (const term of sortedTerms) {
      const firstCh = norm(term).charAt(0);
      if (firstCh && firstCh !== lastLetter) {
        lastLetter = firstCh;
        L.push(`כותרת 5 - ${firstCh}`);
      }
      const entry = context.indexMap.get(term);
      const refs = entry.simans
        .sort((a, b) => a.simanNum - b.simanNum)
        .map(x => {
          const gem = gemOf(x.simanNum);
          const fol = simanPages && simanPages.get(x.simanNum);
          return `סי' ${gem}${fol ? ` (עמ' ${fol})` : ''}`;
        })
        .join(', ');
      L.push(`<TorahBold>${sanitizeForRed(term)}</>${refs ? ' ' + dots(10) + ' ' + refs : ''}`);
      const sortedSubs = [...entry.subs.keys()].sort((a, b) => norm(a).localeCompare(norm(b), 'he'));
      for (const sub of sortedSubs) {
        const subRefs = entry.subs.get(sub)
          .sort((a, b) => a.simanNum - b.simanNum)
          .map(x => {
            const fol = simanPages && simanPages.get(x.simanNum);
            return `<TorahBold>${gemOf(x.simanNum)}</>${fol ? ` (עמ' ${fol})` : ''}`;
          })
          .join(', ');
        L.push(`\u00A0\u00A0\u00A0${sanitizeForRed(sub)} ${dots(8)} ${subRefs}`);
      }
    }
  }

  return L.join('\n');
}

function dots(n) { return ' . '.repeat(Math.max(1, n)).trim(); }

function hebrewNumeral(num) {
  if (num <= 0) return String(num);
  let n = Math.floor(num);
  const chars = [];
  const hundreds = [[400, 'ת'], [300, 'ש'], [200, 'ר'], [100, 'ק']];
  const tens = [[90, 'צ'], [80, 'פ'], [70, 'ע'], [60, 'ס'], [50, 'נ'], [40, 'מ'], [30, 'ל'], [20, 'כ'], [10, 'י']];
  const ones = [[9, 'ט'], [8, 'ח'], [7, 'ז'], [6, 'ו'], [5, 'ה'], [4, 'ד'], [3, 'ג'], [2, 'ב'], [1, 'א']];
  for (const [val, ch] of hundreds) while (n >= val) { chars.push(ch); n -= val; }
  if (n === 15) { chars.push('ט', 'ו'); n = 0; }
  else if (n === 16) { chars.push('ט', 'ז'); n = 0; }
  else {
    for (const [val, ch] of tens) { if (n >= val) { chars.push(ch); n -= val; break; } }
    for (const [val, ch] of ones) { if (n >= val) { chars.push(ch); n -= val; break; } }
  }
  const raw = chars.join('');
  // Exact spelling corrections from legacy build.js::toHebrew.
  const fixes = { 'רע': 'ער', 'רעה': 'ערה', 'רצח': 'רחצ', 'שמד': 'שדמ' };
  return fixes[raw] || raw;
}

// ---------- 7) עיטורי המשך על ה-PageModel (תיבת שאלה, מסגרות, עיטורי סיום) ----------
function pt(v) { return Math.round(v * 0.75 * 100) / 100; }
// px (96 לאינץ') ↔ pt/bp (72 לאינץ'; הפרש pt/bp הוא 0.375% ואינו מורגש בעיטורים)
function ptx(v) { return v * (96 / 72); }

// מדידות בספר הישן (LuaLaTeX/MiKTeX; 136 פתיחות סימן — work/stage6/legacy/siman-layout.csv),
// חציונים ב-bp בין בסיסים:
//   שורת גוף אחרונה → תווית הסימן 75.59 | תווית → שאלה ראשונה 28.44 | שאלה אחרונה → תשובה ראשונה 49.48
//   קו עיטור הסיום = בסיס השורה האחרונה + 35.37 | תיבת השאלה: 17.21 מעל בסיס השאלה הראשונה,
//   10.1 מתחת לבסיס השאלה האחרונה (בגודל 12pt; לגדלים אחרים — יחס לינארי, הנחה מתועדת)
const LEGACY_OPEN_BP = { before: 75.59, label: 28.44, tail: 49.48, ornament: 35.37, boxTop: 17.21, boxBottom: 10.1 };
const PX_PER_BP = 96 / 72;
function bpx(bp) { return bp * PX_PER_BP; }

/**
 * מרחקי פס פתיחת הסימן (px) לפי מודל התיבה של המנוע:
 * baseline = y + max(0, (h − (ascent+descent)·sizePx)/2) + ascent·sizePx (במדידת הטבלה 0.8/0.2).
 * המרחק בין שני בסיסים = גובה השורה הקודמת + הרווח + (הסטת הבסיס של השורה הבאה − של הקודמת),
 * ולכן הרווח = מרחק היעד − גובה קודם − הסטה הבאה + הסטה קודמת.
 */
function h2InflowGaps(settings, measureApi) {
  const api = new measureApi.MeasureAPI(settings, 'table');
  const sizeBody = Number(settings['body-font-size-pt']) || 12;
  const sizeSiman = Number(settings['siman-size-pt']) || 14;
  const hBody = api.lineHeightPx(sizeBody);
  const hSiman = Math.max(18, Math.round(sizeSiman * (96 / 72) * 1.35));
  const off = (h, sizePt) => { const s = sizePt * (96 / 72); return Math.max(0, (h - s) / 2) + 0.8 * s; };
  const oBody = off(hBody, sizeBody), oSiman = off(hSiman, sizeSiman);
  return {
    'h2-inflow-gap-before-px': r2(bpx(LEGACY_OPEN_BP.before) - hBody - oSiman + oBody),
    'h2-inflow-gap-label-px': r2(bpx(LEGACY_OPEN_BP.label) - hSiman - oBody + oSiman),
    'h2-inflow-tail-px': r2(bpx(LEGACY_OPEN_BP.tail) - hBody),
  };
}

/** פתיחות סימן בעמוד: לכל שורת תווית — שורות השאלה שלה (בזרימה או בעמוד פתיחה). */
function simanOpeningsOf(page) {
  const lines = (page.lines || []).filter(l => l && l.projected !== false &&
    (l.area === 'column' || l.area === 'spanning' || l.area === 'structural'));
  const labels = lines.filter(l => l.kind === 'h2-siman-row' || l.kind === 'h2-siman')
    .sort((a, b) => (a.baselineY || 0) - (b.baselineY || 0));
  return labels.map((lb, i) => {
    const yNext = i + 1 < labels.length ? labels[i + 1].baselineY : Infinity;
    const questions = lines
      .filter(l => l !== lb && l.kind === 'heading' && l.level === 2 &&
        (l.baselineY || 0) > (lb.baselineY || 0) && (l.baselineY || 0) < yNext)
      .sort((a, b) => (a.baselineY || 0) - (b.baselineY || 0));
    return { label: lb, questions };
  });
}

/** מלבן ממולא בפעולות PDF (y מתחתית העמוד) — צבע [r,g,b] בטווח 0–1. */
function fillRectOps(pageHPx, x, y, w, h, color) {
  return mkRect(pageHPx, x, y, w, h, color, 'fill');
}
/** מלבן מסוגר בפעולות PDF: עובי קו ב-pt, בלי מילוי. */
function strokeRectOps(pageHPx, x, y, w, h, color, widthPt) {
  const c = color.map(v => Math.round(v * 1000) / 1000).join(' ');
  return [`${c} RG ${widthPt} w ${pt(x)} ${pt(pageHPx - (y + h))} ${pt(w)} ${pt(h)} re S`];
}
/** מצולע ממולא — נקודות [x,y] במערכת העמוד (y כלפי מטה) — בפעולות PDF. */
function polyOps(pageHPx, pts, color) {
  const c = color.map(v => Math.round(v * 1000) / 1000).join(' ');
  return [`${c} rg ` + pts.map(([x, y], i) => `${pt(x)} ${pt(pageHPx - y)} ${i === 0 ? 'm' : 'l'}`).join(' ') + ' h f'];
}
/** עיטור מצולע: אותו צור ב-PDF (polyOps) ובתצוגת ה-DOM (vector/poly — אותו מקור). */
function polyDeco(pageHPx, pts, color, kind, slot) {
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  const x = Math.min(...xs), y = Math.min(...ys);
  return { x, y, w: Math.max(...xs) - x, h: Math.max(...ys) - y, kind, slot, zOrder: 10,
    ink: { type: 'rect', color }, vector: [{ t: 'poly', pts, color }], pdfOps: polyOps(pageHPx, pts, color) };
}
function diamondPts(cx, cy, rx, ry) { return [[cx, cy - ry], [cx + rx, cy], [cx, cy + ry], [cx - rx, cy]]; }
function starPts(cx, cy, R, r) {
  const pts = [];
  for (let k = 0; k < 10; k++) {
    const a = -Math.PI / 2 + k * Math.PI / 5, rad = k % 2 === 0 ? R : r;
    pts.push([cx + rad * Math.cos(a), cy + rad * Math.sin(a)]);
  }
  return pts;
}
/** תיבת הבלוק (איחוד הטורים) בעמוד לפי תיבות השורות — לרבות הזחת הכריכה של אותו עמוד. */
function blockBoxOf(page) {
  let x0 = Infinity, x1 = -Infinity;
  for (const l of (page.lines || [])) {
    if (l.area !== 'column' || l.projected === false || !Number.isFinite(l.x) || !Number.isFinite(l.w)) continue;
    x0 = Math.min(x0, l.x); x1 = Math.max(x1, l.x + l.w);
  }
  return Number.isFinite(x0) && x1 > x0 ? { x0, x1 } : null;
}

function mkRect(pageHPx, x, y, w, h, color, mode) {
  // mode: 'fill' | 'stroke' — pdfOps בפורמט הכותב (y מתחתית העמוד)
  const yTop = pt(pageHPx - (y + h));
  const r = color[0], g = color[1], b = color[2];
  if (mode === 'fill') {
    return [`${r} ${g} ${b} rg ${pt(x)} ${yTop} ${pt(w)} ${pt(h)} re f`];
  }
  return [`${r} ${g} ${b} RG 1 w ${pt(x)} ${yTop} ${pt(w)} ${pt(h)} re S`];
}

/** תיבת השאלה (shaded/framed/side_bar), מסגרות עמוד, עיטורי סיום, מסגרות שער. */
function decorateTorah(pageModel, config, geoSpec, fontBytes) {
  const G = geoSpec.geo;
  const pageHPx = G.PAGE_H;
  const qStyle = config.questionBoxStyle || 'classic';
  const borderStyle = config.pageBorderStyle || 'none';
  const ornStyle = config.ornamentStyle || 'diamonds';
  const titleStyle = config.titlePageStyle || 'classic';
  const pages = pageModel.pages || [];

  const addDeco = (page, deco) => { if (!page.decorations) page.decorations = []; page.decorations.push(deco); };

  // --- תיבת השאלה סביב שורות השאלה של כל פתיחת סימן (shaded/framed/side_bar) ---
  // כמו buildQBlock במקור: \fboxsep=8pt סביב מיני-עמודה ברוחב 0.82\textwidth; התיבה
  // ממורכזת על מרכז הבלוק ומוצללת מתחת לטקסט (zOrder שלילי — לפני המילים בכותב).
  if (qStyle === 'shaded' || qStyle === 'framed' || qStyle === 'side_bar') {
    const pad = ptx(8);
    for (const p of pages) {
      for (const op of simanOpeningsOf(p)) {
        if (!op.questions.length) continue;
        const first = op.questions[0], last = op.questions[op.questions.length - 1];
        const scale = (Number(first.sizePt) || 12) / 12;
        const x = first.x - pad;
        const w = first.w + pad * 2;
        const y = first.baselineY - bpx(LEGACY_OPEN_BP.boxTop) * scale;
        const bottom = last.baselineY + bpx(LEGACY_OPEN_BP.boxBottom) * scale;
        if (qStyle === 'shaded') {
          addDeco(p, { x, y, w, h: bottom - y, kind: 'torah-qbox', slot: 'qbox', zOrder: -1,
            ink: { type: 'rect', color: [0.94, 0.94, 0.94] }, pdfOps: fillRectOps(pageHPx, x, y, w, bottom - y, [0.94, 0.94, 0.94]) });
        } else if (qStyle === 'framed') {
          addDeco(p, { x, y, w, h: bottom - y, kind: 'torah-qbox', slot: 'qbox', zOrder: 10,
            ink: { type: 'rect', stroke: { color: [0.55, 0.55, 0.55], widthPt: 0.55 } },
            pdfOps: strokeRectOps(pageHPx, x, y, w, bottom - y, [0.55, 0.55, 0.55], 0.55) });
        } else { // side_bar: \vrule width 2.2pt (black!65) בצד ימין של השאלה
          const barW = ptx(2.2);
          addDeco(p, { x: x - barW, y: first.y, w: barW, h: (last.y + (last.h || 0)) - first.y, kind: 'torah-qbox', slot: 'qbox-bar', zOrder: 10,
            ink: { type: 'rect', color: [0.35, 0.35, 0.35] }, pdfOps: fillRectOps(pageHPx, x - barW, first.y, barW, (last.y + (last.h || 0)) - first.y, [0.35, 0.35, 0.35]) });
        }
      }
    }
  }

  // --- קווים ומעויצים סביב תווית הסימן (simanHeaderStyle=decorated) ומסגרת תווית (boxed) ---
  const simanStyle = config.simanHeaderStyle || 'classic';
  for (const p of pages) {
    for (const op of simanOpeningsOf(p)) {
      const lb = op.label;
      const words = (lb.words || []).filter(w => w && Number.isFinite(w.x));
      if (!words.length) continue;
      const textX0 = Math.min(...words.map(w => w.x));
      const textX1 = Math.max(...words.map(w => w.x + (w.w || 0)));
      const bl = lb.baselineY;
      if (simanStyle === 'decorated' && Number.isFinite(bl)) {
        // {\rule{1.5cm}{0.5pt}}[6pt][♦ 7pt] סימן ג׳ [7pt ♦][6pt]{\rule{1.5cm}{0.5pt}} — צבע black!55,
        // הקו מורם 3pt, המעוין (scriptsize \blacklozenge) מורם 1pt
        const gray = [0.45, 0.45, 0.45], black = [0, 0, 0];
        const lozW = ptx(5.37), lozH = ptx(6.97), gapText = ptx(7), gapRule = ptx(6);
        const ruleL = ptx(42.52), ruleT = ptx(0.5);
        const yRule = bl - ptx(3.5);
        for (const side of [-1, 1]) {
          const lozCx = side < 0 ? textX0 - gapText - lozW / 2 : textX1 + gapText + lozW / 2;
          const ruleX0 = side < 0 ? lozCx - lozW / 2 - gapRule - ruleL : lozCx + lozW / 2 + gapRule;
          addDeco(p, { x: ruleX0, y: yRule, w: ruleL, h: ruleT, kind: 'torah-siman-orn', slot: side < 0 ? 'siman-rule-l' : 'siman-rule-r', zOrder: 10,
            ink: { type: 'rect', color: gray }, pdfOps: fillRectOps(pageHPx, ruleX0, yRule, ruleL, ruleT, gray) });
          addDeco(p, polyDeco(pageHPx, diamondPts(lozCx, bl - ptx(2.49), lozW / 2, lozH / 2), black, 'torah-siman-orn', side < 0 ? 'siman-loz-l' : 'siman-loz-r'));
        }
      } else if (simanStyle === 'boxed' && Number.isFinite(bl)) {
        // \fcolorbox{black!60}{black!3} — fboxsep 5pt, fboxrule 0.6pt, \hspace{10pt} מכל צד
        const sizePt = Number(lb.sizePt) || 13.5;
        const padX = ptx(15.6), padTop = ptx(sizePt * 0.72 + 5), padBot = ptx(sizePt * 0.25 + 5);
        const bx = textX0 - padX, bw = textX1 - textX0 + padX * 2, by = bl - padTop, bh = padTop + padBot;
        addDeco(p, { x: bx, y: by, w: bw, h: bh, kind: 'torah-siman-orn', slot: 'siman-box', zOrder: -1,
          ink: { type: 'rect', color: [0.97, 0.97, 0.97] },
          pdfOps: [...fillRectOps(pageHPx, bx, by, bw, bh, [0.97, 0.97, 0.97])] });
        addDeco(p, { x: bx, y: by, w: bw, h: bh, kind: 'torah-siman-orn', slot: 'siman-box-frame', zOrder: 10,
          ink: { type: 'rect', stroke: { color: [0.4, 0.4, 0.4], widthPt: 0.6 } },
          pdfOps: strokeRectOps(pageHPx, bx, by, bw, bh, [0.4, 0.4, 0.4], 0.6) });
      }
    }
  }

  // --- עיטור סיום-סימן (\torahornament) בסוף העמוד של השורה האחרונה של הסימן ---
  // העיטור נשאר צמוד לשורה האחרונה של הסימן שהסתיים (כמו \par\nopagebreak במקור), גם כשפתיחת
  // הסימן הבא עברה לעמוד חדש — ואינו עולה לראש העמוד הבא מעל הכותרת (פגם בספר הישן).
  if (ornStyle !== 'none') {
    const lastBodyBefore = (pageIdx, labelY) => {
      const p = pages[pageIdx];
      const bodyOf = (pg, maxY) => (pg.lines || []).filter(l => l.area === 'column' && l.projected !== false &&
        !(l.kind === 'heading' && l.level === 2) && l.kind !== 'h2-siman-row' &&
        (maxY == null || (l.baselineY || 0) < maxY)).reduce((m, l) => Math.max(m, l.baselineY || 0), -Infinity);
      let bl = bodyOf(p, labelY - 1);
      if (Number.isFinite(bl)) return { page: pageIdx, baselineY: bl };
      for (let k = pageIdx - 1; k >= 0; k--) {
        bl = bodyOf(pages[k], null);
        if (Number.isFinite(bl)) return { page: k, baselineY: bl };
      }
      return null;
    };
    // הבסיס הנמוך ביותר בספר = גבול התחתון של הבלוק בפועל (לריסון העיטור בתוך הבלוק)
    let lowBl = -Infinity;
    for (const p of pages) {
      for (const l of (p.lines || [])) {
        if (l.area === 'column' && l.projected !== false) lowBl = Math.max(lowBl, l.baselineY || 0);
      }
    }
    const ends = new Map(); // מפתח: אינדקס עמוד → בסיס אחרון
    pages.forEach((p, i) => {
      for (const op of simanOpeningsOf(p)) {
        const b = lastBodyBefore(i, op.label.baselineY || 0);
        if (b && !ends.has(b.page)) ends.set(b.page, b.baselineY);
      }
    });
    // סוף הספר: העמוד האחרון שיש בו שורות גוף (הסימן האחרון)
    for (let i = pages.length - 1; i >= 0; i--) {
      const bl = (pages[i].lines || []).filter(l => l.area === 'column' && l.projected !== false)
        .reduce((m, l) => Math.max(m, l.baselineY || 0), -Infinity);
      if (Number.isFinite(bl)) { ends.set(i, bl); break; }
    }
    for (const [i, lastBl] of ends) {
      const p = pages[i];
      if (!p || (p.type !== 'regular' && p.type !== 'sign-open')) continue;
      // בסיס שורת העיטור במקור = בסיס אחרון + 32.95 (הקו מורם 2.2pt ⇒ מרכזו ב-35.37); לא מעבר לתחתית הבלוק
      let baseY = lastBl + bpx(32.95);
      const maxY = Math.max(lowBl, lastBl) + bpx(6) - bpx(2.42);
      if (baseY > maxY) baseY = lastBl + bpx(9);
      // מרכז הבלוק של אותו עמוד (העיטור ממורכז ב-\begin{center} על רוחב הטקסט)
      const block = blockBoxOf(p);
      const cx = block ? (block.x0 + block.x1) / 2 : G.PAGE_W / 2;
      const gray = [0.35, 0.35, 0.35], dark = [0.25, 0.25, 0.25], black = [0, 0, 0];
      const ruleDeco = (rx, yTop, len, thick, color) => ({ x: rx, y: yTop, w: len, h: thick, kind: 'torah-orn', slot: 'orn-line', zOrder: 10,
        ink: { type: 'rect', color }, pdfOps: fillRectOps(pageHPx, rx, yTop, len, thick, color) });
      const decos = [];
      if (ornStyle === 'line') {
        // \color{black!55}\rule{3.8cm}{0.5pt} — הקו יושב על הבסיס
        decos.push(ruleDeco(cx - ptx(53.86), baseY - ptx(0.5), ptx(107.72), ptx(0.5), [0.45, 0.45, 0.45]));
      } else if (ornStyle === 'stars') {
        // {\color{black!70}\normalsize$\star$\hspace{10pt}$\star$\hspace{10pt}$\star$}
        const starW = 2 * 4.4 * Math.sin(72 * Math.PI / 180), starH = 4.4 * (1 + Math.cos(36 * Math.PI / 180));
        for (const k of [-1, 0, 1]) {
          decos.push(polyDeco(pageHPx, starPts(cx + k * (starW + 10), baseY - (starH - 4.4), 4.4, 0.382 * 4.4), [0.3, 0.3, 0.3], 'torah-orn', 'orn-star'));
        }
      } else if (ornStyle === 'flourish') {
        // \rule{1.6cm}{0.35pt} (black!55, מורם 2.8pt) · 4pt · \bullet (black!75, מורם 1.2pt) · 5pt ·
        // ריבוע 4.6pt מסובב 45° (מורם 0.2pt) · 5pt · \bullet · 4pt · \rule — מידות הכוכב/הנקודה לפי המקור (לא נמדדו)
        const ruleL = ptx(45.35), yRule = baseY - ptx(2.8) - ptx(0.35);
        const bigHalf = ptx(4.6 * Math.SQRT1_2), bulletR = ptx(1.8), bulletDx = bigHalf + ptx(5) + bulletR, ruleDx = bulletDx + bulletR + ptx(4);
        for (const side of [-1, 1]) {
          decos.push(ruleDeco(side < 0 ? cx - ruleDx - ruleL : cx + ruleDx, yRule, ruleL, ptx(0.35), [0.45, 0.45, 0.45]));
          const bc = [cx + side * bulletDx, baseY - ptx(3.8)];
          decos.push(polyDeco(pageHPx, Array.from({ length: 12 }, (_, k) => {
            const a = k * Math.PI / 6; return [bc[0] + bulletR * Math.cos(a), bc[1] + bulletR * Math.sin(a)];
          }), dark, 'torah-orn', 'orn-diamond'));
        }
        decos.push(polyDeco(pageHPx, diamondPts(cx, baseY - ptx(2.5), bigHalf, bigHalf), black, 'torah-orn', 'orn-diamond'));
      } else {
        // diamonds (ברירת המחדל): \rule{1.2cm}{0.45pt} (black!65, מורם 2.2pt) · 5pt · ריבוע 2.6pt
        // מסובב 45° (black!75, מורם 1.2pt) · 5pt · ריבוע 4.6pt (מורם 0.2pt) · 5pt · · · — הכול ממורכז
        const ruleL = ptx(34.02), yRule = baseY - ptx(2.65);
        const smallHalf = ptx(2.6 * Math.SQRT1_2), bigHalf = ptx(4.6 * Math.SQRT1_2);
        const smallDx = bigHalf + ptx(5) + smallHalf, ruleDx = smallDx + smallHalf + ptx(5);
        for (const side of [-1, 1]) {
          decos.push(ruleDeco(side < 0 ? cx - ruleDx - ruleL : cx + ruleDx, yRule, ruleL, ptx(0.45), gray));
          decos.push(polyDeco(pageHPx, diamondPts(cx + side * smallDx, baseY - ptx(2.5), smallHalf, smallHalf), dark, 'torah-orn', 'orn-diamond'));
        }
        decos.push(polyDeco(pageHPx, diamondPts(cx, baseY - ptx(2.5), bigHalf, bigHalf), black, 'torah-orn', 'orn-diamond'));
      }
      for (const d of decos) addDeco(p, d);
    }
  }

  // --- מסגרת עמוד (single/double) — כמו pageBorderHook ---
  if (borderStyle === 'single' || borderStyle === 'double') {
    const m1 = 20 * PT_TO_PX;
    for (const p of pages) {
      if (p.type === 'shaar-main' || p.type === 'blank') continue;
      const c1 = borderStyle === 'double' ? [0.55, 0.55, 0.55] : [0.45, 0.45, 0.45];
      addDeco(p, { x: m1, y: m1, w: G.PAGE_W - 2 * m1, h: G.PAGE_H - 2 * m1, kind: 'torah-border', slot: 'border-1', zOrder: 10, ink: { type: 'rect', stroke: { color: c1, widthPt: 1 } }, pdfOps: mkRect(pageHPx, m1, m1, G.PAGE_W - 2 * m1, G.PAGE_H - 2 * m1, c1, 'stroke') });
      if (borderStyle === 'double') {
        const m2 = 24 * PT_TO_PX;
        addDeco(p, { x: m2, y: m2, w: G.PAGE_W - 2 * m2, h: G.PAGE_H - 2 * m2, kind: 'torah-border', slot: 'border-2', zOrder: 10, ink: { type: 'rect', stroke: { color: [0.6, 0.6, 0.6], widthPt: 1 } }, pdfOps: mkRect(pageHPx, m2, m2, G.PAGE_W - 2 * m2, G.PAGE_H - 2 * m2, [0.6, 0.6, 0.6], 'stroke') });
      }
    }
  }

  // --- מסגרות ועיטורי עמוד השער (כמו buildTitlePageLatex) ---
  const titlePage = pages.find(p => p.type === 'shaar-main');
  if (titlePage) {
    if (titleStyle === 'double_frame') {
      const m1 = 0.3 * CM_TO_PX, m2 = m1 + 0.55 * CM_TO_PX;
      addDeco(titlePage, { x: m1, y: m1, w: G.PAGE_W - 2 * m1, h: G.PAGE_H - 2 * m1, kind: 'torah-title-frame', slot: 'tf1', zOrder: 10, ink: { type: 'rect', stroke: { color: [0.15, 0.15, 0.15], widthPt: 1 } }, pdfOps: mkRect(pageHPx, m1, m1, G.PAGE_W - 2 * m1, G.PAGE_H - 2 * m1, [0.15, 0.15, 0.15], 'stroke') });
      addDeco(titlePage, { x: m2, y: m2, w: G.PAGE_W - 2 * m2, h: G.PAGE_H - 2 * m2, kind: 'torah-title-frame', slot: 'tf2', zOrder: 10, ink: { type: 'rect', stroke: { color: [0.55, 0.55, 0.55], widthPt: 1 } }, pdfOps: mkRect(pageHPx, m2, m2, G.PAGE_W - 2 * m2, G.PAGE_H - 2 * m2, [0.55, 0.55, 0.55], 'stroke') });
    }
    if (titleStyle === 'ornate_frame') {
      const sx = G.PAGE_W / (515.91 * PT_TO_PX), sy = G.PAGE_H / (728.5 * PT_TO_PX);
      const X = v => v * PT_TO_PX * sx, Y = v => v * PT_TO_PX * sy;
      const dark = [38 / 255, 38 / 255, 38 / 255], gray = [89 / 255, 89 / 255, 89 / 255], light = [115 / 255, 115 / 255, 115 / 255];
      const bar = (slot,x,y,w,h) => {
        const px=X(x), py=Y(y), pw=X(w), ph=Y(h);
        addDeco(titlePage,{x:px,y:py,w:pw,h:ph,kind:'torah-title-frame',slot,zOrder:10,
          ink:{type:'rect',color:dark},pdfOps:fillRectOps(pageHPx,px,py,pw,ph,dark)});
      };
      const rule = (slot,x0,x1,y,widthBp,color) => {
        const h=widthBp*PT_TO_PX*sy, px=X(x0), py=Y(y)-h/2, pw=X(x1-x0);
        addDeco(titlePage,{x:px,y:py,w:pw,h,kind:'torah-title-orn',slot,zOrder:10,
          ink:{type:'rect',color},pdfOps:fillRectOps(pageHPx,px,py,pw,h,color)});
      };
      bar('tf-top',74.75,93.16,360.73,1.79);
      bar('tf-bottom',74.75,618.95,360.73,1.79);
      bar('tf-left',74.75,94.06,1.79,525.79);
      bar('tf-right',433.69,94.06,1.79,525.79);
      const ix=X(81.53), iy=Y(100.19), iw=X(347.18), ih=Y(513.53);
      addDeco(titlePage,{x:ix,y:iy,w:iw,h:ih,kind:'torah-title-frame',slot:'tf-inner',zOrder:10,
        ink:{type:'rect',stroke:{color:light,widthPt:0.498}},
        pdfOps:strokeRectOps(pageHPx,ix,iy,iw,ih,light,0.498)});
      for (const [label,y] of [['top',188.37],['bottom',530.00]]) {
        rule(label+'-left',125.72,245.15,y,0.498,gray);
        rule(label+'-right',265.08,384.52,y,0.498,gray);
      }
      rule('middle-left',204.24,238.25,379.94,0.448,gray);
      rule('middle-right',271.98,306.00,379.94,0.448,gray);
      addDeco(titlePage,polyDeco(pageHPx,diamondPts(X(243.23),Y(381.155),X(1.83),Y(1.83)),
        [64/255,64/255,64/255],'torah-title-orn','middle-diamond-left'));
      addDeco(titlePage,polyDeco(pageHPx,diamondPts(X(251.88),Y(382.15),X(3.24),Y(3.24)),
        [0,0,0],'torah-title-orn','middle-diamond-center'));
      addDeco(titlePage,polyDeco(pageHPx,diamondPts(X(263.34),Y(381.155),X(1.83),Y(1.83)),
        [64/255,64/255,64/255],'torah-title-orn','middle-diamond-right'));
      for (const [slot,y] of [['top-center',189.62],['bottom-center',531.24]]) {
        addDeco(titlePage,polyDeco(pageHPx,diamondPts(X(255.12),Y(y),X(3.99),Y(3.99)),
          [0,0,0],'torah-title-orn',slot));
      }
    }
    if (titleStyle === 'minimal') {
      const rw = G.PAGE_W * 0.28;
      const y1 = G.PAGE_H * 0.13, y2 = G.PAGE_H * 0.33;
      for (const [label, yr] of [['tfm-1', y1], ['tfm-2', y2]]) {
        addDeco(titlePage, { x: G.PAGE_W / 2 - rw / 2, y: yr, w: rw, h: 1, kind: 'torah-title-orn', slot: label, zOrder: 10, ink: { type: 'rect', color: [0.45, 0.45, 0.45] }, pdfOps: mkRect(pageHPx, G.PAGE_W / 2 - rw / 2, yr, rw, 1, [0.45, 0.45, 0.45], 'fill') });
      }
    }
  }
}

// ---------- 8) איסוף מספרי עמודים לפי סימן מה-PageModel ----------
// מפתח: מספר סימן סודר (1..N) → מספר העמוד המודפס בעמוד שבו נפתח הסימן. הפתיחות מזוהות
// לפי שורות התווית של המנוע (בזרימה או בעמוד פתיחה), לפי סדר העמודים.
function collectSimanFolios(pageModel) {
  const map = new Map();
  let i = 0;
  for (const p of (pageModel.pages || [])) {
    for (const op of simanOpeningsOf(p)) {
      i++;
      const folioText = p.folio && p.folio.text ? String(p.folio.text) : String(i);
      map.set(op.label.simanIndex != null ? op.label.simanIndex : i, folioText);
    }
  }
  return map;
}

// ---------- 9) הרינדור המלא ----------
async function renderBook(context, opts = {}) {
  const config = context.config || {};
  const geoSpec = configToGeometrySpec(config);
  global.__TORAH_GEOMETRY_SPEC = geoSpec;
  global.__TORAH_SHAAR_SPEC = configToShaarSpec(config);

  // טעינת המנוע — רק אחרי הצבת המפרטים (הקבועים מפורקים בזמן ה-require)
  const pipeline = require('./red-engine/core/pipeline');
  const { getDefaultSettings } = require('./red-engine/core/settings-registry');
  const { exportPdfFromModel } = require('./red-engine/output/export-api');
  const measureApi = require('./red-engine/typography/measure-api');

  const pair = resolveFontPair(config);
  const fonts = registerTorahFonts(measureApi, pair);
  const bodyBytes = fs.readFileSync(path.join(FONTS_DIR, pair.body.reg));

  const settings = { ...getDefaultSettings(), ...configToRedSettings(config, fonts, geoSpec) };
  // מרחקי פס פתיחת הסימן לפי המדידה בספר הישן ומודל התיבה של המנוע (לאחר רישום הגופנים)
  Object.assign(settings, h2InflowGaps(settings, measureApi));

  const log = opts.log || (() => {});
  // Build the TOC from the semantic source hierarchy, not the full H2 question heading.
  const torahTocStructure = (context.structured || []).map(part => ({
    title: sanitizeForRed(part.pName),
    halachot: (part.halList || []).map(halacha => ({
      title: sanitizeForRed(halacha.hName),
      simanim: (halacha.simanList || []).map(siman => ({
        simanNum: Number(siman.simanNum) || 0,
        simanLabel: hebrewNumeral(Number(siman.simanNum) || 0),
        // Legacy build.js emits \tocsiman from s.meta.tocTitle only.
        // Do not substitute the full question or a filename-derived title.
        tocTitle: sanitizeForRed((siman.meta && siman.meta.tocTitle) || '')
      }))
    }))
  }));
  const typesetEnv = { torahTocStructure };

  // מעבר ראשון — עימוד ללא מספרי עמודים במפתח
  log('מעבר 1: עימוד ראשוני (מיקום סימנים ועמודים)...');
  const src1 = buildRedSource(context, {});
  const t0 = Date.now();
  const result1 = pipeline.typeset(src1, settings, typesetEnv);
  log(`  הושלם: ${result1.pageModel.pages.length} עמודים (${((Date.now() - t0) / 1000).toFixed(1)} שניות)`);

  const simanPages = collectSimanFolios(result1.pageModel);

  // מעבר שני — מפתח עניינים עם מספרי עמודים (כמו שתי ההרצות של LuaLaTeX)
  log('מעבר 2: עימוד סופי כולל מפתח העניינים...');
  const src2 = buildRedSource(context, { simanPages });
  let result;
  if (src2 === src1) {
    result = result1;
  } else {
    const t1 = Date.now();
    result = pipeline.typeset(src2, settings, typesetEnv);
    log(`  הושלם: ${result.pageModel.pages.length} עמודים (${((Date.now() - t1) / 1000).toFixed(1)} שניות)`);
  }

  // עיטורי המשך (תיבת שאלה, מסגרות, עיטורי סיום)
  decorateTorah(result.pageModel, config, geoSpec, bodyBytes);

  // ייצוא PDF
  log('ייצוא PDF (גופנים מוטמעים, סימניות, קישורי תוכן)...');
  const exp = exportPdfFromModel(result.pageModel, settings, bodyBytes, fonts.bodyFont, {});
  if (!exp.ok) throw new Error('ייצוא ה-PDF נכשל: ' + exp.error);

  return {
    pdfBytes: Buffer.from(exp.bytes),
    pages: result.pageModel.pages.length,
    simanPages,
    result,
    src: src2,
    fonts,
  };
}

module.exports = { configToGeometrySpec, configToShaarSpec, resolveFontPair, registerTorahFonts, latexToRedLine, latexToPlain, configToRedSettings, h2InflowGaps, simanOpeningsOf, buildRedSource, decorateTorah, renderBook, collectSimanFolios, hebrewNumeral, sanitizeForRed, FN_OPEN, FN_CLOSE, CM_TO_PX, PT_TO_PX, r2, getActivePageDimensions, clampNum, LEGACY_OPEN_BP };
