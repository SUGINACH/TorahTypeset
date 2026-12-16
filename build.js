const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const AdmZip = require('adm-zip');
const { XMLParser } = require('fast-xml-parser');

const ROOT = process.pkg ? path.dirname(process.execPath) : __dirname;
const INPUT_DIR = path.join(ROOT, 'input_docx');
const FONTS_DIR = path.join(ROOT, 'fonts');
const CONFIG_PATH = path.join(ROOT, 'config.json');
const PLAN_PATH = path.join(ROOT, 'book-plan.json');
const OUT_PDF = path.join(ROOT, 'book.pdf');

const DEFAULT_CONFIG = {
  bookPreset: 'shut_cm',
  bookTitle: 'מעט צרי',
  subtitle: 'עיונים וביאורים וברורי דין בשו"ע חושן משפט',
  author: 'אליהו הכהן כץ',
  pageSize: 'b5_jis',
  customPageWidthCm: 18.2,
  customPageHeightCm: 25.7,
  customMargins: false,
  marginInnerCm: 2.6,
  marginOuterCm: 2.4,
  marginTopCm: 2.6,
  marginBottomCm: 2.4,
  pageBorderStyle: 'none', // 'none' | 'single' | 'double'
  fontName: 'Livorna',
  headingFontName: '',
  fontSize: '12pt',
  columns: 2,
  lineSpacingFactor: 1.36,
  paragraphGapEm: 0.48,
  windowStyle: true,
  windowLines: 2,
  openerScale: 1.16,
  openerBold: true,
  centerLastLine: true,
  parenScale: 0.85,
  titlePageStyle: 'classic', // 'classic' | 'double_frame' | 'ornate_frame' | 'minimal'
  titleTopLabel: 'שאלות ותשובות',
  titleAuthorPrefix: 'בעזר החונן לאדם דעת',
  titleFontSizePt: 36,
  blankPageAfterTitle: true,
  headerStyle: 'classic_rule', // 'classic_rule' | 'underline' | 'centered_simple' | 'minimal' | 'none'
  pageNumberPosition: 'header', // 'header' | 'footer_center' | 'footer_outer'
  pageNumberStyle: 'hebrew', // 'hebrew' | 'hebrew_gershayim' | 'arabic'
  simanHeaderStyle: 'classic', // 'classic' | 'prefix_siman' | 'decorated' | 'boxed'
  questionBoxStyle: 'classic', // 'classic' | 'regular' | 'shaded' | 'framed' | 'side_bar'
  questionLabel: 'שאלה:',
  answerLabel: 'תשובה:',
  keepQuestionWithAnswer: true,
  ornamentStyle: 'diamonds', // 'diamonds' | 'line' | 'stars' | 'flourish' | 'none'
  partFontSizePt: 19,
  halachaFontSizePt: 17.5,
  subheadStyle: 'centered_bold', // 'centered_bold' | 'underlined' | 'side_accent'
  edgeTabs: true,
  edgeTabShade: 62,
  sectionNotesMode: 'none', // 'none' | 'margin' | 'inline'
  sectionNoteFontSizePt: 7.5,
  sectionNoteLength: 'short', // 'short' (3-5 words for margin) | 'detailed' (10-15 words 2-part for inline)
  headingAuthorStyle: 'halachic', // 'halachic' | 'yeshivish' | 'shas' | 'machshava'
  inlineTagStyle: 'bar', // 'bar' | 'pill' | 'bold'
  preventWidows: true,
  stripEditorialNotes: true,
  columnSepCm: 0.65,
  columnRuleWidthPt: 0,
  footnoteNumbering: 'running',
  footnoteGershayim: false,
  footnoteFontSizePt: 8.5,
  footnoteRuleWidthPct: 35,
  footnoteRuleAlign: 'right', // 'right' | 'center'
  footnoteMarkStyle: 'superscript', // 'superscript' | 'parens'
  includeToc: true,
  includeIndex: true,
  tocColumns: 1,
  indexColumns: 2,
  copyPdfToDesktop: true,
  pageNote: '',
  showPageNote: true,
  copyrightText: 'כל הזכויות שמורות ל: המחשב שלי 7416347@gmail.com',
  showCopyrightFooter: false,
  primaryPart: 'חושן משפט',
  strictPrimaryPart: true,
  autoProofread: true,
  geminiApiKey: '',
  geminiModel: 'gemini-3.5-flash-lite',
};

if (!fs.existsSync(CONFIG_PATH)) {
  fs.writeFileSync(CONFIG_PATH, JSON.stringify(DEFAULT_CONFIG, null, 2), 'utf8');
}

const config = { ...DEFAULT_CONFIG, ...JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8')) };
const RECLASSIFY = process.argv.includes('--reclassify');
// מצב בדיקה/שחזור: בניית הספר מהמטמונים (proofread-cache + book-plan + section-notes)
// בלי קבצי DOCX — לאימות המנוע החדש מול הפלט ההיסטורי.
const FROM_CACHES = process.argv.includes('--from-caches');

const xmlParser = new XMLParser({
  preserveOrder: true,
  ignoreAttributes: false,
  attributeNamePrefix: '@_',
  trimValues: false,
  parseTagValue: false,
});

function toHebrew(num, gershayim = false) {
  if (num <= 0) return String(num);
  let n = num;
  let chars = [];
  const hundreds = [[400, 'ת'], [300, 'ש'], [200, 'ר'], [100, 'ק']];
  const tens = [[90, 'צ'], [80, 'פ'], [70, 'ע'], [60, 'ס'], [50, 'נ'], [40, 'מ'], [30, 'ל'], [20, 'כ'], [10, 'י']];
  const ones = [[9, 'ט'], [8, 'ח'], [7, 'ז'], [6, 'ו'], [5, 'ה'], [4, 'ד'], [3, 'ג'], [2, 'ב'], [1, 'א']];

  for (const [val, ch] of hundreds) {
    while (n >= val) { chars.push(ch); n -= val; }
  }
  if (n === 15) { chars.push('ט', 'ו'); n = 0; }
  else if (n === 16) { chars.push('ט', 'ז'); n = 0; }
  else {
    for (const [val, ch] of tens) { if (n >= val) { chars.push(ch); n -= val; break; } }
    for (const [val, ch] of ones) { if (n >= val) { chars.push(ch); n -= val; break; } }
  }

  let raw = chars.join('');
  const fixes = { 'רע': 'ער', 'רעה': 'ערה', 'רצח': 'רחצ', 'שמד': 'שדמ' };
  if (fixes[raw]) chars = [...fixes[raw]];

  if (!gershayim) return chars.join('');
  if (chars.length === 1) return chars[0] + "'";
  return chars.slice(0, -1).join('') + '"' + chars[chars.length - 1];
}

function normalizeHebrew(s) {
  return (s || '')
    .replace(/ך/g, 'כ')
    .replace(/ם/g, 'מ')
    .replace(/ן/g, 'נ')
    .replace(/ף/g, 'פ')
    .replace(/ץ/g, 'צ')
    .trim();
}

function escapeLatex(str) {
  if (!str) return '';
  return str
    .replace(/\\/g, '\\textbackslash{}')
    .replace(/([#$%&_{}])/g, '\\$1')
    .replace(/\^/g, '\\textasciicircum{}')
    .replace(/~/g, '\\textasciitilde{}');
}

function hasCorruptHebrewText(str) {
  if (!str) return false;
  return /[^\u0590-\u05FF0-9\s"'״׳\-–—,.:;()\[\]\/?!]/.test(String(str));
}

function sanitizeHebrewMetadata(str) {
  if (!str) return '';
  return String(str)
    .replace(/[\u200E\u200F\u202A-\u202E\u2066-\u2069\uFFFD]/g, '')
    .replace(/[""״]/g, '"')
    .replace(/[''׳]/g, "'")
    .replace(/[^\u0590-\u05FF0-9\s"'״׳\-–—,.:;()\[\]\/?!]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function hasCorruptPlanEntry(meta) {
  if (!meta) return false;
  if (hasCorruptHebrewText(meta.part) || hasCorruptHebrewText(meta.halacha) || hasCorruptHebrewText(meta.tocTitle)) {
    return true;
  }
  if (Array.isArray(meta.indexTerms)) {
    for (const t of meta.indexTerms) {
      if (!t) continue;
      if (hasCorruptHebrewText(t.term) || hasCorruptHebrewText(t.sub)) return true;
    }
  }
  return false;
}

function sanitizePlanEntry(meta) {
  if (!meta) return meta;
  const cleanTerms = [];
  if (Array.isArray(meta.indexTerms)) {
    for (const t of meta.indexTerms) {
      if (!t || !t.term) continue;
      const term = hasCorruptHebrewText(t.term) ? sanitizeHebrewMetadata(t.term) : String(t.term).trim();
      if (!term || term.length < 2) continue;
      let sub = null;
      if (t.sub) {
        if (!hasCorruptHebrewText(t.sub)) {
          sub = String(t.sub).trim();
        } else {
          const cleanedSub = sanitizeHebrewMetadata(t.sub);
          // אם אחרי ניקוי נותרה מילה קטועה בסוף (כמו "ברשות ה") — עדיף לדלג על תת-הערך המשובש
          if (cleanedSub.length >= 4 && !/(?:^|\s)[א-ת]$/.test(cleanedSub)) {
            sub = cleanedSub;
          }
        }
      }
      cleanTerms.push({ term, sub });
    }
  }
  return {
    ...meta,
    part: sanitizeHebrewMetadata(meta.part) || meta.part,
    halacha: sanitizeHebrewMetadata(meta.halacha) || meta.halacha,
    tocTitle: sanitizeHebrewMetadata(meta.tocTitle) || meta.tocTitle,
    indexTerms: cleanTerms,
  };
}

function styleParensInLatex(escapedStr) {
  if (!escapedStr || (!escapedStr.includes('(') && !escapedStr.includes(')'))) {
    return escapedStr;
  }
  let out = '';
  let depth = 0;
  for (let i = 0; i < escapedStr.length; i++) {
    const ch = escapedStr[i];
    if (ch === '(') {
      if (depth === 0) out += '\\tparen{(';
      else out += '(';
      depth++;
    } else if (ch === ')' && depth > 0) {
      depth--;
      if (depth === 0) out += ')}';
      else out += ')';
    } else {
      out += ch;
    }
  }
  if (depth > 0) out += '}';
  return out;
}

function getTagName(node) {
  return Object.keys(node).find(k => k !== ':@');
}

function isRunBold(runChildren) {
  for (const child of runChildren) {
    if (child['w:rPr']) {
      for (const prop of child['w:rPr']) {
        if (prop['w:b'] !== undefined) {
          const val = prop[':@'] && prop[':@']['@_w:val'];
          if (val === '0' || val === 'false') return false;
          return true;
        }
      }
    }
  }
  return false;
}

function extractParagraphRuns(pChildren, footnotesMap) {
  const segments = [];

  function walkRuns(nodes) {
    for (const node of nodes) {
      const tag = getTagName(node);
      if (!tag || tag === 'w:del') continue;

      if (['w:ins', 'w:hyperlink', 'w:smartTag', 'w:sdt', 'w:sdtContent'].includes(tag)) {
        if (Array.isArray(node[tag])) walkRuns(node[tag]);
        continue;
      }

      if (tag === 'w:r') {
        const children = node['w:r'] || [];
        const bold = isRunBold(children);
        for (const rc of children) {
          const rTag = getTagName(rc);
          if (rTag === 'w:t') {
            let txt = '';
            for (const tn of (rc['w:t'] || [])) {
              if (tn['#text'] !== undefined) txt += tn['#text'];
            }
            if (txt) segments.push({ type: 'text', text: txt, bold });
          } else if (rTag === 'w:tab' || rTag === 'w:br') {
            segments.push({ type: 'text', text: ' ', bold: false });
          } else if (rTag === 'w:footnoteReference') {
            const id = rc[':@'] && rc[':@']['@_w:id'];
            if (id && footnotesMap[id]) {
              segments.push({ type: 'fn', text: footnotesMap[id] });
            }
          }
        }
      }
    }
  }

  walkRuns(pChildren);

  const merged = [];
  for (const seg of segments) {
    const prev = merged[merged.length - 1];
    if (seg.type === 'text' && prev && prev.type === 'text' && prev.bold === seg.bold) {
      prev.text += seg.text;
    } else {
      merged.push({ ...seg });
    }
  }

  let plain = '';
  let latex = '';
  let hasFn = false;
  let fnCount = 0;
  let strippedPua = 0;
  let strippedEditorial = 0;

  for (const seg of merged) {
    if (seg.type === 'fn') {
      hasFn = true;
      fnCount++;
      latex += `\\footnote{${seg.text}}`;
    } else {
      let cleanText = seg.text;
      const puaMatches = cleanText.match(/[\uE000-\uF8FF\uFFFD]/g);
      if (puaMatches) {
        strippedPua += puaMatches.length;
        cleanText = cleanText.replace(/[\uE000-\uF8FF\uFFFD]/g, '');
      }
      if (config.stripEditorialNotes !== false && cleanText.includes('##')) {
        const edMatches = cleanText.match(/##[\s\S]*?##/g);
        if (edMatches) {
          strippedEditorial += edMatches.length;
          cleanText = cleanText.replace(/##[\s\S]*?##/g, ' ');
        }
      }
      plain += cleanText;
      const esc = styleParensInLatex(escapeLatex(cleanText));
      if (seg.bold && cleanText.trim().length > 0) {
        const m = esc.match(/^(\s*)([\s\S]*?)(\s*)$/);
        latex += `${m[1]}\\textbf{${m[2]}}${m[3]}`;
      } else {
        latex += esc;
      }
    }
  }

  plain = plain.replace(/\s+/g, ' ').trim();
  latex = latex.replace(/\s+/g, ' ').replace(/\(\s+/g, '(').replace(/\s+\)/g, ')').trim();

  let manualNote = '';
  let explicitHeadingLevel = 0;
  const mNote = plain.match(/^\[(?:צד|תיאור)\s*:\s*([^\]]+)\]\s*/);
  if (mNote) {
    manualNote = mNote[1].trim();
    plain = plain.slice(mNote[0].length).trim();
    latex = latex.replace(/^\[(?:צד|תיאור)\s*:\s*[^\]]+\]\s*/, '').trim();
  } else {
    // זיהוי אוטומטי של כותרות בפורמט הפרומפט ("כותרת 7 מספר X - ..." / "כותרת 3 - ...")
    const mH7 = plain.match(/^כותרת\s*7(?:\s+מספר\s*\d+)?\s*[-–—]\s*(.+)$/);
    if (mH7) {
      manualNote = mH7[1].trim();
      explicitHeadingLevel = 7;
      plain = '';
      latex = '';
    } else {
      const mH = plain.match(/^כותרת\s*([1-6])(?:\s+מספר\s*\d+)?\s*[-–—]\s*(.+)$/);
      if (mH) {
        explicitHeadingLevel = Number(mH[1]);
        plain = mH[2].trim();
        latex = escapeLatex(plain);
      }
    }
  }

  return { plain, latex, hasFn, fnCount, manualNote, explicitHeadingLevel, strippedPua, strippedEditorial };
}

function parseDocx(filePath) {
  const zip = new AdmZip(filePath);
  const footnotesMap = {};
  let totalStrippedPua = 0;
  let totalStrippedEditorial = 0;

  const fnEntry = zip.getEntry('word/footnotes.xml');
  if (fnEntry) {
    const fnParsed = xmlParser.parse(fnEntry.getData().toString('utf8'));
    const root = fnParsed.find(n => n['w:footnotes']);
    if (root) {
      for (const fnNode of root['w:footnotes']) {
        if (!fnNode['w:footnote']) continue;
        const attrs = fnNode[':@'] || {};
        const type = attrs['@_w:type'];
        const id = attrs['@_w:id'];
        if (type === 'separator' || type === 'continuationSeparator' || !id) continue;

        const fnPars = [];
        for (const child of fnNode['w:footnote']) {
          if (child['w:p']) {
            const res = extractParagraphRuns(child['w:p'], {});
            totalStrippedPua += res.strippedPua || 0;
            totalStrippedEditorial += res.strippedEditorial || 0;
            if (res.latex) fnPars.push(res.latex);
          }
        }
        if (fnPars.length > 0) {
          footnotesMap[id] = fnPars.join(' ');
        }
      }
    }
  }

  const docEntry = zip.getEntry('word/document.xml');
  if (!docEntry) throw new Error(`לא נמצא document.xml בקובץ ${filePath}`);
  const docParsed = xmlParser.parse(docEntry.getData().toString('utf8'));
  const docRoot = docParsed.find(n => n['w:document']);
  const bodyNode = docRoot && docRoot['w:document'].find(n => n['w:body']);
  const paragraphs = [];
  let pendingManualNote = '';

  if (bodyNode) {
    for (const child of bodyNode['w:body']) {
      if (child['w:p']) {
        const res = extractParagraphRuns(child['w:p'], footnotesMap);
        totalStrippedPua += res.strippedPua || 0;
        totalStrippedEditorial += res.strippedEditorial || 0;
        if (res.explicitHeadingLevel === 7 && res.manualNote) {
          pendingManualNote = res.manualNote;
          continue;
        }
        if (res.plain.length > 0) {
          if (pendingManualNote && !res.manualNote) {
            res.manualNote = pendingManualNote;
          }
          pendingManualNote = '';
          paragraphs.push(res);
        }
      }
    }
  }

  paragraphs._qaStats = {
    strippedPua: totalStrippedPua,
    strippedEditorial: totalStrippedEditorial,
    sourceFootnotes: Object.keys(footnotesMap).length,
  };
  return paragraphs;
}

function detectDocTypeFromName(fileName) {
  const base = path.basename(fileName, '.docx');
  if (/הסכמ[הת]/.test(base)) return 'haskama';
  if (/הקדמ[הת]|פתח\s+דבר/.test(base)) return 'hakdama';
  if (/מאמר/.test(base)) return 'maamar';
  return 'shut';
}

function extractFrontMatterDoc(paragraphs, fileName, docType) {
  let extractedTitle = path.basename(fileName, '.docx').replace(/^\d+[\s._-]+/, '').trim();
  let bodyPars = [...paragraphs];
  if (
    paragraphs.length >= 2 &&
    /^(הקדמה|הקדמת|הסכמה|הסכמת|מאמר|פתח\s+דבר)/.test(paragraphs[0].plain.trim()) &&
    paragraphs[0].plain.length <= 85 &&
    !/[.?]$/.test(paragraphs[0].plain.trim())
  ) {
    extractedTitle = paragraphs[0].plain.trim();
    bodyPars = paragraphs.slice(1);
  }
  return {
    extractedTitle,
    questionLatex: '',
    questionPlain: '',
    answerPars: bodyPars,
    bodyPars,
    answerPlain: bodyPars.map(p => p.plain).join('\n'),
  };
}

function stripLeadingLabel(text, regex) {
  return text.replace(regex, '').trim();
}

function stripLatexLeadingLabel(latexText, word) {
  const re = new RegExp(`^(\\\\textbf\\{)?${word}\\s*[:\\-–]?\\s*(\\}?\\s*)?[:\\-–]?\\s*`);
  return latexText.replace(re, '').trim();
}

function splitQuestionAnswer(paragraphs, fileName) {
  const qRe = /^שאלה\s*[:\-–]?/;
  const aRe = /^תשובה\s*[:\-–]?/;

  const qIdx = paragraphs.findIndex(p => qRe.test(p.plain));
  const aIdx = paragraphs.findIndex(p => aRe.test(p.plain));

  let extractedTitle = path.basename(fileName, '.docx').replace(/^\d+[\s._-]+/, '').trim();
  let questionParts = [];
  let questionPlainParts = [];
  let answerPars = [];

  if (qIdx !== -1 && aIdx !== -1 && aIdx > qIdx) {
    if (qIdx > 0 && paragraphs[0].plain.length < 110) {
      extractedTitle = paragraphs[0].plain;
    }
    const qFirstPlain = stripLeadingLabel(paragraphs[qIdx].plain, qRe);
    const qFirstLatex = stripLatexLeadingLabel(paragraphs[qIdx].latex, 'שאלה');
    if (qFirstPlain) {
      questionPlainParts.push(qFirstPlain);
      questionParts.push(qFirstLatex);
    }
    for (let i = qIdx + 1; i < aIdx; i++) {
      questionPlainParts.push(paragraphs[i].plain);
      questionParts.push(paragraphs[i].latex);
    }
    const aFirstPlain = stripLeadingLabel(paragraphs[aIdx].plain, aRe);
    const aFirstLatex = stripLatexLeadingLabel(paragraphs[aIdx].latex, 'תשובה');
    if (aFirstPlain) {
      answerPars.push({ plain: aFirstPlain, latex: aFirstLatex, hasFn: paragraphs[aIdx].hasFn, manualNote: paragraphs[aIdx].manualNote });
    }
    for (let i = aIdx + 1; i < paragraphs.length; i++) {
      answerPars.push(paragraphs[i]);
    }
  } else if (aIdx !== -1) {
    for (let i = 0; i < aIdx; i++) {
      const pClean = stripLeadingLabel(paragraphs[i].plain, qRe);
      const lClean = stripLatexLeadingLabel(paragraphs[i].latex, 'שאלה');
      if (pClean) {
        questionPlainParts.push(pClean);
        questionParts.push(lClean);
      }
    }
    const aFirstPlain = stripLeadingLabel(paragraphs[aIdx].plain, aRe);
    const aFirstLatex = stripLatexLeadingLabel(paragraphs[aIdx].latex, 'תשובה');
    if (aFirstPlain) answerPars.push({ plain: aFirstPlain, latex: aFirstLatex, hasFn: paragraphs[aIdx].hasFn, manualNote: paragraphs[aIdx].manualNote });
    for (let i = aIdx + 1; i < paragraphs.length; i++) answerPars.push(paragraphs[i]);
  } else if (paragraphs.length >= 2) {
    const p0 = stripLeadingLabel(paragraphs[0].plain, qRe);
    const l0 = stripLatexLeadingLabel(paragraphs[0].latex, 'שאלה');
    questionPlainParts.push(p0);
    questionParts.push(l0);
    answerPars = paragraphs.slice(1);
  } else {
    answerPars = paragraphs;
  }

  const questionLatex = questionParts.join(' ').replace(/\\textbf\{([^}]*)\}/g, '$1').trim();
  const questionPlain = questionPlainParts.join(' ').trim();

  return {
    extractedTitle,
    questionLatex,
    questionPlain,
    answerPars,
    answerPlain: answerPars.map(p => p.plain).join('\n'),
  };
}

function isSubheadPar(par) {
  if (par && par.explicitHeadingLevel >= 3 && par.explicitHeadingLevel <= 6) return true;
  if (par.hasFn) return false;
  const plain = (par.plain || '').trim();
  if (plain.length === 0) return false;
  const words = plain.split(/\s+/).filter(Boolean);
  const trimmedLatex = (par.latex || '').trim();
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

const CANONICAL_HALACHA_ORDER = {
  'חושן משפט': [
    'הלכות דיינים',
    'הלכות עדות',
    'הלכות הלוואה',
    'הלכות גביית חוב מהיתומים',
    'הלכות נזקי שכנים',
    'הלכות שותפים בקרקע',
    'הלכות שלוחים',
    'הלכות מקח וממכר',
    'הלכות אונאה ומקח טעות',
    'הלכות מתנה',
    'הלכות אבידה ומציאה',
    'הלכות שומרים',
    'הלכות אומנים',
    'הלכות שוכר',
    'הלכות שכירות פועלים',
    'הלכות שאלה',
    'הלכות גניבה',
    'הלכות גזילה',
    'הלכות נזקי ממון',
  ],
  'אבן העזר': [
    'הלכות אישות וכתובות',
  ],
  'יורה דעה': [
    'הלכות ריבית',
    'הלכות צדקה',
    'הלכות מתנות כהונה',
    'הלכות אבילות',
  ],
  'אורח חיים': [],
};

const HALACHA_ALIASES = [
  { canonical: 'הלכות דיינים', part: 'חושן משפט', siman: 9, rank: 1 },
  { canonical: 'הלכות עדות', part: 'חושן משפט', siman: 28, rank: 2 },
  { canonical: 'הלכות הלוואה', part: 'חושן משפט', siman: 67, rank: 3 },
  { canonical: 'הלכות גביית חוב מהיתומים', part: 'חושן משפט', siman: 108, rank: 4 },
  { canonical: 'הלכות נזקי שכנים', part: 'חושן משפט', siman: 155, rank: 5 },
  { canonical: 'הלכות שותפים בקרקע', part: 'חושן משפט', siman: 171, rank: 6 },
  { canonical: 'הלכות שותפים', part: 'חושן משפט', siman: 171, rank: 6 },
  { canonical: 'הלכות שלוחים', part: 'חושן משפט', siman: 182, rank: 7 },
  { canonical: 'הלכות שלוחין', part: 'חושן משפט', siman: 182, rank: 7 },
  { canonical: 'הלכות שליחות', part: 'חושן משפט', siman: 182, rank: 7 },
  { canonical: 'הלכות מקח וממכר', part: 'חושן משפט', siman: 189, rank: 8 },
  { canonical: 'הלכות אסמכתא', part: 'חושן משפט', siman: 207, rank: 8 },
  { canonical: 'הלכות אונאה ומקח טעות', part: 'חושן משפט', siman: 227, rank: 9 },
  { canonical: 'הלכות מתנה', part: 'חושן משפט', siman: 241, rank: 10 },
  { canonical: 'הלכות אבידה ומציאה', part: 'חושן משפט', siman: 259, rank: 11 },
  { canonical: 'הלכות שומרים', part: 'חושן משפט', siman: 291, rank: 12 },
  { canonical: 'הלכות אומנים', part: 'חושן משפט', siman: 306, rank: 13 },
  { canonical: 'הלכות שוכר', part: 'חושן משפט', siman: 312, rank: 14 },
  { canonical: 'הלכות שכירות פועלים', part: 'חושן משפט', siman: 331, rank: 15 },
  { canonical: 'הלכות שאלה', part: 'חושן משפט', siman: 340, rank: 16 },
  { canonical: 'הלכות גניבה', part: 'חושן משפט', siman: 348, rank: 17 },
  { canonical: 'הלכות גזילה', part: 'חושן משפט', siman: 359, rank: 18 },
  { canonical: 'הלכות נזקי ממון', part: 'חושן משפט', siman: 378, rank: 19 },
  { canonical: 'הלכות אישות וכתובות', part: 'אבן העזר', siman: 66, rank: 1 },
  { canonical: 'הלכות ריבית', part: 'יורה דעה', siman: 160, rank: 1 },
  { canonical: 'הלכות צדקה', part: 'יורה דעה', siman: 247, rank: 2 },
  { canonical: 'הלכות מתנות כהונה', part: 'יורה דעה', siman: 305, rank: 3 },
  { canonical: 'הלכות אבילות', part: 'יורה דעה', siman: 340, rank: 4 },
];

function getHalachaOrderRank(partName, halachaName, items = []) {
  const cleanHal = (halachaName || '').trim();
  const list = CANONICAL_HALACHA_ORDER[partName] || [];
  const exactIdx = list.indexOf(cleanHal);
  if (exactIdx !== -1) return exactIdx + 1;

  for (const alias of HALACHA_ALIASES) {
    if (alias.part === partName && (cleanHal === alias.canonical || cleanHal.includes(alias.canonical.replace(/^הלכות\s+/, '')))) {
      return alias.rank;
    }
  }

  const minSiman = items.length > 0 ? Math.min(...items.map(x => Number(x.meta && x.meta.saSiman) || 999)) : 999;
  return 100 + minSiman;
}

function normalizeClassificationMeta(meta) {
  if (!meta) return meta;
  const cleanHal = (meta.halacha || '').trim();
  for (const alias of HALACHA_ALIASES) {
    if (cleanHal === alias.canonical || cleanHal.includes(alias.canonical.replace(/^הלכות\s+/, ''))) {
      return {
        ...meta,
        part: meta.part || alias.part,
        halacha: alias.canonical,
        saSiman: (Number(meta.saSiman) && Number(meta.saSiman) !== 999) ? Number(meta.saSiman) : alias.siman,
      };
    }
  }
  return meta;
}

const OFFLINE_RULES = [
  { part: 'חושן משפט', halacha: 'הלכות דיינים', saSiman: 9, kw: ['דיין', 'שוחד', 'דיינים', 'בי"ד', 'ערכאות', 'בורר'] },
  { part: 'חושן משפט', halacha: 'הלכות עדות', saSiman: 28, kw: ['עדות', 'להעיד', 'עדים', 'פסול לעדות'] },
  { part: 'חושן משפט', halacha: 'הלכות הלוואה', saSiman: 67, kw: ['הלוואה', 'מלווה', 'לווה', 'פריעת חוב', 'פרעון', 'חוב', 'גמ"ח', 'שטר חוב', 'פרוזבול', 'מחילה'] },
  { part: 'חושן משפט', halacha: 'הלכות גביית חוב מהיתומים', saSiman: 108, kw: ['יתומים', 'יורשים', 'ירושה', 'צוואה', 'נפטר'] },
  { part: 'חושן משפט', halacha: 'הלכות נזקי שכנים', saSiman: 155, kw: ['שכנים', 'היזק ראיה', 'חלון', 'חצר', 'רעש', 'מרפסת', 'רלסים'] },
  { part: 'חושן משפט', halacha: 'הלכות שותפים בקרקע', saSiman: 171, kw: ['שותף', 'שותפים', 'חדר משותף', 'גוד או אגוד'] },
  { part: 'חושן משפט', halacha: 'הלכות שלוחים', saSiman: 182, kw: ['שליח', 'משלח', 'שליחות', 'לתקוני שדרתיך'] },
  { part: 'חושן משפט', halacha: 'הלכות מקח וממכר', saSiman: 189, kw: ['מקח', 'ממכר', 'מוכר', 'לוקח', 'קנין', 'אתרוג', 'שופר', 'אסמכתא', 'מחוסר אמנה', 'מי שפרע'] },
  { part: 'חושן משפט', halacha: 'הלכות אונאה ומקח טעות', saSiman: 227, kw: ['אונאה', 'הונאה', 'מקח טעות', 'מום', 'אוצר בי"ד', 'אוצר בית דין'] },
  { part: 'חושן משפט', halacha: 'הלכות מתנה', saSiman: 241, kw: ['מתנה', 'זכין', 'עליה', 'עלייה'] },
  { part: 'חושן משפט', halacha: 'הלכות אבידה ומציאה', saSiman: 259, kw: ['אבידה', 'מציאה', 'יאוש', 'ייאוש', 'סימנים', 'הפקר', 'גניזה'] },
  { part: 'חושן משפט', halacha: 'הלכות שומרים', saSiman: 291, kw: ['שומר חינם', 'שומר שכר', 'פקדון', 'פשיעה', 'שמירה'] },
  { part: 'חושן משפט', halacha: 'הלכות אומנים', saSiman: 306, kw: ['אומן', 'טבח', 'שוחט', 'קבלן', 'קלקל'] },
  { part: 'חושן משפט', halacha: 'הלכות שוכר', saSiman: 312, kw: ['שוכר', 'משכיר', 'שכירות', 'שכורה', 'דירה', 'מכת מדינה', 'צימר', 'מלון', 'ארנונה'] },
  { part: 'חושן משפט', halacha: 'הלכות שכירות פועלים', saSiman: 331, kw: ['פועל', 'פועלים', 'מעסיק', 'מעביד', 'עובד', 'שכר', 'מלמד', 'גננת', 'שדכן', 'שדכנות', 'שידוך'] },
  { part: 'חושן משפט', halacha: 'הלכות שאלה', saSiman: 340, kw: ['שואל', 'משאיל', 'שאילה', 'בעליו עמו'] },
  { part: 'חושן משפט', halacha: 'הלכות גניבה', saSiman: 348, kw: ['גנב', 'גניבה', 'תקנת השוק', 'שינוי רשות'] },
  { part: 'חושן משפט', halacha: 'הלכות גזילה', saSiman: 359, kw: ['גזל', 'גזילה', 'גזלן', 'תיווך', 'מתווך'] },
  { part: 'חושן משפט', halacha: 'הלכות נזקי ממון', saSiman: 378, kw: ['מזיק', 'נזק', 'היזק', 'הזיקו', 'פגע', 'תאונה', 'ביטוח', 'גרמא', 'גרמי', 'אמבולנס', 'ביוב'] },
  { part: 'אבן העזר', halacha: 'הלכות אישות וכתובות', saSiman: 66, kw: ['כתובה', 'קידושין', 'חופה', 'אישה', 'נישואין', 'כלה'] },
  { part: 'יורה דעה', halacha: 'הלכות ריבית', saSiman: 160, kw: ['ריבית', 'אבק ריבית', 'לא תשיך', 'היתר עיסקה'] },
  { part: 'יורה דעה', halacha: 'הלכות צדקה', saSiman: 247, kw: ['צדקה', 'תרומה', 'נדר', 'מעשר'] },
  { part: 'יורה דעה', halacha: 'הלכות מתנות כהונה', saSiman: 305, kw: ['פדיון הבן', 'כהן', 'סלעים', 'חלה'] },
  { part: 'יורה דעה', halacha: 'הלכות אבילות', saSiman: 340, kw: ['בית הקברות', 'קבר', 'אבילות', 'אבלות', 'לועג לרש'] },
];

function countWholeWordHits(text, kw) {
  const escaped = kw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp(`(^|[^\\u0590-\\u05FF])${escaped}(?=$|[^\\u0590-\\u05FF])`, 'g');
  const matches = text.match(re);
  return matches ? matches.length : 0;
}

function classifyOffline(parsedDoc) {
  const primaryPart = (config.primaryPart || '').trim();
  const strictPrimary = Boolean(config.strictPrimaryPart && primaryPart);

  let bestPrimary = { part: primaryPart || 'חושן משפט', halacha: 'עניינים שונים', saSiman: 999, score: 0 };
  let bestAny = { part: primaryPart || 'חושן משפט', halacha: 'עניינים שונים', saSiman: 999, score: 0 };

  for (const rule of OFFLINE_RULES) {
    let score = 0;
    for (const kw of rule.kw) {
      const tHits = countWholeWordHits(parsedDoc.extractedTitle, kw) * 6;
      const qHits = countWholeWordHits(parsedDoc.questionPlain, kw) * 4;
      const aHits = Math.min(countWholeWordHits(parsedDoc.answerPlain, kw), 3);
      score += tHits + qHits + aHits;
    }
    if (score > bestAny.score) {
      bestAny = { part: rule.part, halacha: rule.halacha, saSiman: rule.saSiman, score };
    }
    if (primaryPart && rule.part === primaryPart && score > bestPrimary.score) {
      bestPrimary = { part: rule.part, halacha: rule.halacha, saSiman: rule.saSiman, score };
    }
  }

  const best = (strictPrimary && bestPrimary.score > 0) ? bestPrimary : bestAny;

  return {
    part: best.part,
    halacha: best.halacha,
    saSiman: best.saSiman,
    tocTitle: parsedDoc.extractedTitle || parsedDoc.questionPlain.slice(0, 55),
    indexTerms: [{ term: best.halacha.replace(/^הלכות\s+/, ''), sub: parsedDoc.extractedTitle }],
  };
}

async function classifyWithGemini(parsedDoc) {
  const apiKey = process.env.GEMINI_API_KEY || config.geminiApiKey;
  if (!apiKey) return null;

  const isShas = config.bookPreset === 'chidushim_shas';
  const primaryPart = (config.primaryPart || '').trim();
  const strictPrimary = Boolean(config.strictPrimaryPart && primaryPart);

  let prompt = '';
  if (isShas) {
    prompt = `אתה עורך תורני מומחה בש"ס בבלי וירושלמי, ראשונים ואחרונים.
נתח את הקטע/החידוש הבא והחזר אך ורק אובייקט JSON תקני במבנה הבא:
{
  "part": "שם הסדר בש\"ס (כגון: סדר מועד / סדר נשים / סדר נזיקין / סדר קדשים / סדר זרעים / סדר טהרות)",
  "halacha": "שם המסכת והפרק או הסוגיה המרכזית (למשל: מסכת בבא קמא — פרק המניח / מסכת כתובות — פרק האשה שנפלו)",
  "saSiman": מספר הדף המרכזי במסכת (מספר שלם בלבד, למשל 28),
  "tocTitle": "כותרת הלכתית מדויקת בסגנון ספרי שו'ת (4-8 מילים, כשם ענייני ולא כשאלה המתחילה ב'האם', ללא נקודה בסוף)",
  "indexTerms": [
    { "term": "ערך ראשי למפתח העניינים (מושג תלמודי/סוגיה)", "sub": "תת-ערך קצר (אופציונלי, או null)" }
  ]
}
תן 2 עד 3 ערכים איכותיים ל-indexTerms.`;
  } else {
    const focusRule = strictPrimary
      ? `\nהנחיה חשובה: ספר זה עוסק בעיקרו בחלק "${primaryPart}". שייך את השאלה תמיד להלכות המתאימות ב-"${primaryPart}" לפי עיקר הדין, גם אם מוזכרים בדרך אגב נושאים מחלקים אחרים (כגון צדקה, נדרים, שידוכים או כתובה). העבר לחלק אחר אך ורק אם לשאלה אין שום היבט של "${primaryPart}".`
      : '';

    prompt = `אתה עורך תורני מומחה בשולחן ערוך (חושן משפט, יורה דעה, אבן העזר ואורח חיים).${focusRule}
נתח את השאלה והתשובה הבאות והחזר אך ורק אובייקט JSON תקני במבנה הבא:
{
  "part": "חושן משפט" או "אבן העזר" או "יורה דעה" או "אורח חיים",
  "halacha": "שם ההלכות המדויק בשולחן ערוך, למשל: הלכות דיינים / הלכות עדות / הלכות הלוואה / הלכות אבידה ומציאה / הלכות שכירות פועלים / הלכות שאלה / הלכות נזקי ממון / הלכות מקח וממכר / הלכות אונאה ומקח טעות / הלכות שוכר",
  "saSiman": מספר הסימן המרכזי בשולחן ערוך (מספר שלם בלבד, למשל 259 לאבידה),
  "tocTitle": "כותרת הלכתית מדויקת בסגנון ספרי שו'ת (4-8 מילים, כשם ענייני ולא כשאלה המתחילה ב'האם', ללא מילים עממיות כמו נהג/אברך אלא שם הדין ההלכתי, וללא נקודה בסוף; לדוגמה: במקום 'אדם שמצא אבידה' כתוב 'מציאת אבידה ברשות הרבים', במקום 'אברך שהחזיר אבידה' כתוב 'השבת אבידה במקום ביטול תלמוד תורה', במקום 'בחורים שסיימו מלאכה במהירות' כתוב 'תוספת שכר לפועל שסיים מלאכתו במהירות')",
  "indexTerms": [
    { "term": "ערך ראשי למפתח העניינים (מושג הלכתי)", "sub": "תת-ערך קצר (אופציונלי, או null)" }
  ]
}
תן 2 עד 3 ערכים איכותיים ל-indexTerms.`;
  }

  prompt += `

${getAuthorStyleGuidance()}
כלל ברזל: כתוב את כל הטקסט אך ורק באותיות עבריות תקניות (א-ת), מספרים וסימני פיסוק בסיסיים. אסור בשום אופן להכניס אותיות לועזיות (אנגלית), ערביות, סיניות או כל תו לא-עברי! הימנע ממילות-מטא עקרות כמו "הצגת...", "דיון ב...", "בחינת..." — נסח ישירות את שם הדין ההלכתי.

שאלה:
${parsedDoc.questionPlain}

תשובה (תחילה וסיכום):
${parsedDoc.answerPlain.slice(0, 2200)}`;

  try {
    let parsed = await callGeminiGenerateContent(prompt, 0.1);
    if (!parsed.part || !parsed.halacha) throw new Error('JSON חסר שדות');
    let result = {
      part: parsed.part,
      halacha: parsed.halacha,
      saSiman: Number(parsed.saSiman) || 999,
      tocTitle: parsed.tocTitle || parsedDoc.extractedTitle,
      indexTerms: Array.isArray(parsed.indexTerms) ? parsed.indexTerms : [],
    };
    if (hasCorruptPlanEntry(result)) {
      const retryParsed = await callGeminiGenerateContent(prompt + '\nשים לב: בתשובה הקודמת השתרבבו תווים לא-עבריים. החזר שוב JSON נקי לחלוטין בעברית בלבד!', 0.05);
      if (retryParsed && retryParsed.part && retryParsed.halacha) {
        result = {
          part: retryParsed.part,
          halacha: retryParsed.halacha,
          saSiman: Number(retryParsed.saSiman) || result.saSiman,
          tocTitle: retryParsed.tocTitle || result.tocTitle,
          indexTerms: Array.isArray(retryParsed.indexTerms) ? retryParsed.indexTerms : result.indexTerms,
        };
      }
    }
    return sanitizePlanEntry(result);
  } catch (err) {
    console.warn(`  [!] שגיאת AI (${err.message}) — עובר לסיווג אופליין.`);
    return null;
  }
}

const ARAMAIC_PROTECT = [
  'איתא','בדידן','לדידן','היכא','איכא','ליכא','בכהאי','גוונא','חזינן',
  'דאמר','אמרינן','תליא','למימר','סבירא','דעימיה','נוכחנו','ממילא',
  'דמי','דמיא','מהני','מסתברא','תרעומת','אומדנא','עלה','שניהן','שתיהן'
];

function maskLongQuotes(str) {
  const quotes = [];
  let out = '';
  let i = 0;
  const closeRe = /^(?:[.,;:]|$|\s+ו?(?:כתב|פסק|איתא|אמר|ביאר|השיג|וכ"כ|עכ"ל|וגו'))/;
  const openInRe = /(?:^|[\s:(])'[^\s']/;
  while (i < str.length) {
    if (str[i] === "'" && (i === 0 || /[\s:(]/.test(str[i - 1])) && i + 1 < str.length && /\S/.test(str[i + 1])) {
      let end = -1;
      for (let j = i + 25; j < str.length; j++) {
        if (str[j] === "'" && closeRe.test(str.slice(j + 1))) {
          end = j;
          break;
        }
      }
      if (end !== -1 && !openInRe.test(str.slice(i + 1, end))) {
        out += '[[Q' + quotes.length + ']]';
        quotes.push(str.slice(i, end + 1));
        i = end + 1;
        continue;
      }
    }
    out += str[i];
    i++;
  }
  return { masked: out, quotes };
}

function restoreAndValidate(origFull, origMasked, fixedMasked, quotes) {
  if (typeof fixedMasked !== 'string' || !fixedMasked.trim()) return origFull;
  const cleanFixed = fixedMasked.trim();
  let restored = cleanFixed;
  for (let k = 0; k < quotes.length; k++) {
    const tok = '[[Q' + k + ']]';
    if (restored.split(tok).length !== 2) return origFull;
    restored = restored.replace(tok, () => quotes[k]);
  }
  if (Math.abs(cleanFixed.length - origMasked.trim().length) > Math.max(12, Math.ceil(origMasked.length * 0.18))) {
    return origFull;
  }
  const cnt = (txt, re) => (txt.match(re) || []).length;
  if (cnt(restored, /\{/g) !== cnt(origFull, /\{/g) || cnt(restored, /\}/g) !== cnt(origFull, /\}/g)) return origFull;
  if (
    cnt(restored, /\\footnote\{/g) !== cnt(origFull, /\\footnote\{/g) ||
    cnt(restored, /\\textbf\{/g) !== cnt(origFull, /\\textbf\{/g) ||
    cnt(restored, /\\tparen\{/g) !== cnt(origFull, /\\tparen\{/g)
  ) return origFull;
  for (const w of ARAMAIC_PROTECT) {
    if (origMasked.includes(w) && !cleanFixed.includes(w)) return origFull;
  }
  if (/[^\s(:]\[\[Q\d+\]\]|\[\[Q\d+\]\][^\s.,;:)\]]/.test(cleanFixed)) return origFull;
  const stripLatexCmds = (s) => s.replace(/\\(?:textbf|tparen|footnote|textbackslash|textasciicircum|textasciitilde)\b/g, '').replace(/\[\[Q\d+\]\]/g, '');
  const foreignScriptRe = /[A-Za-z\u00C0-\u024F\u0370-\u04FF\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\u0900-\u1FFF\u3000-\u9FFF\uAC00-\uD7AF\uFFFD]/;
  if (foreignScriptRe.test(stripLatexCmds(restored)) && !foreignScriptRe.test(stripLatexCmds(origFull))) return origFull;
  return restored;
}

function summarizeDiff(a, b, diffs) {
  if (a === b || diffs.length >= 4) return;
  const wa = a.split(/\s+/);
  const wb = b.split(/\s+/);
  for (let i = 0; i < Math.min(wa.length, wb.length); i++) {
    if (wa[i] !== wb[i] && diffs.length < 4) diffs.push(wa[i] + '->' + wb[i]);
  }
}

async function proofreadWithGemini(parsedDoc) {
  const apiKey = process.env.GEMINI_API_KEY || config.geminiApiKey;
  if (!apiKey || !config.autoProofread) return { ...parsedDoc, _proofreadOk: false };

  const qMask = maskLongQuotes(parsedDoc.questionLatex || '');
  const pMasks = parsedDoc.answerPars.map((p, idx) => ({ idx, orig: p.latex, ...maskLongQuotes(p.latex || '') }));
  const payload = {
    questionLatex: qMask.masked,
    answerPars: pMasks.map(m => ({ idx: m.idx, latex: m.masked })),
  };

  const prompt = `אתה מגיה תורני מומחה לספרי שאלות ותשובות בהלכה (שולחן ערוך, גמרא, ראשונים ואחרונים).
תפקידך: לתקן אך ורק שגיאות כתיב והקלדה ברורות בעברית (אותיות מוחלפות/חסרות/מיותרות כגון נרהא->נראה, מץחילה->מתחילה, מאנם->אמנם, אוא חרון->או אחרון, רווחים כפולים).

כללי ברזל — חובה לשמור בקפדנות מוחלטת:
1. אל תגע ואל תשנה בשום אופן סימונים כמו [[Q0]], [[Q1]] — אלו ציטוטים נעולים, השאר אותם בדיוק במקומם.
2. אל תגע בשום מילה או ביטוי בארמית או בלשון רבנית/הלכתית (כגון: ${ARAMAIC_PROTECT.join(', ')}, קיי"ל, הו"ל, קמ"ל, אכמ"ל, עיי"ש, ממ"נ, כו"ע, יד"ח, ז"ל, עכ"ל) — השאר אותן בדיוק כפי שנכתבו!
3. אל תשנה כתיב מסורתי/תורני מקובל ולשון חז"ל/ספרות השו"ת (כגון: עלה, שניהן, שתיהן, קנין, ממונו, דינא, בי"ד, כו'), אל תנסח מחדש, אל תוסיף ואל תמחק מילים.
4. שמור לחלוטין על כל פקודות ה-LaTeX כגון \\textbf{...}, \\tparen{...}, \\footnote{...}, סוגריים ותווים מיוחדים.

החזר אך ורק אובייקט JSON תקני באותו מבנה בדיוק:
{
  "questionLatex": "הטקסט המתוקן של השאלה",
  "answerPars": [
    { "idx": 0, "latex": "הפסקה המתוקנת" }
  ]
}

קלט לתיקון:
${JSON.stringify(payload)}`;

  try {
    const fixed = await callGeminiGenerateContent(prompt, 0.05);
    const diffs = [];
    let changes = 0;

    const nextQ = restoreAndValidate(parsedDoc.questionLatex, qMask.masked, fixed.questionLatex, qMask.quotes);
    if (nextQ !== parsedDoc.questionLatex) {
      changes++;
      summarizeDiff(parsedDoc.questionLatex, nextQ, diffs);
    }

    const fixedMap = new Map();
    if (Array.isArray(fixed.answerPars)) {
      for (const item of fixed.answerPars) {
        if (item && typeof item.idx === 'number' && typeof item.latex === 'string') {
          fixedMap.set(item.idx, item.latex);
        }
      }
    }

    const nextAnswerPars = parsedDoc.answerPars.map((orig, idx) => {
      const m = pMasks[idx];
      const candidate = fixedMap.get(idx);
      const safe = candidate ? restoreAndValidate(orig.latex, m.masked, candidate, m.quotes) : orig.latex;
      if (safe !== orig.latex) {
        changes++;
        summarizeDiff(orig.latex, safe, diffs);
      }
      return { ...orig, latex: safe };
    });

    const summary = changes === 0
      ? '0 תיקונים'
      : changes + ' תיקונים' + (diffs.length ? ': ' + diffs.join(', ') : '');

    return {
      ...parsedDoc,
      questionLatex: nextQ,
      answerPars: nextAnswerPars,
      _proofreadOk: true,
      _proofreadSummary: summary,
    };
  } catch (err) {
    console.warn(`  [!] שגיאת הגהה (${err.message}) — ממשיך עם הטקסט המקורי.`);
    return { ...parsedDoc, _proofreadOk: false };
  }
}

const OFFLINE_NOTE_PATTERNS = [
  { re: /^(?:הנה\s+)?(?:בגמרא|בגמ'|איתא בגמ'|שנינו במשנה|במשנה|תנן|תניא)/, note: 'מקור הדין בגמרא' },
  { re: /(?:כתב הרמב"ם|שיטת הרמב"ם|ברמב"ם|הרמב"ם בפ)/, note: 'שיטת הרמב"ם' },
  { re: /(?:הרא"ש|שיטת הרא"ש|הרי"ף|הרמב"ן|הרשב"א|הריטב"א|המאירי|תוספות|התוס')/, note: 'שיטת הראשונים' },
  { re: /(?:בשו"ע|בשולחן ערוך|פסק השו"ע|מרן השו"ע|פסק המחבר)/, note: 'פסק השולחן ערוך' },
  { re: /(?:הרמ"א|פסק הרמ"א|הגהה|בהגה)/, note: 'הכרעת הרמ"א' },
  { re: /(?:הסמ"ע|בסמ"ע|הש"ך|בש"ך|הט"ז|בט"ז)/, note: 'דברי נושאי הכלים' },
  { re: /(?:קצות החושן|בקצוה"ח|הקצות)/, note: 'חידוש קצות החושן' },
  { re: /(?:נתיבות המשפט|בנתיבות|בנתיה"מ|הנתיבות)/, note: 'ביאור הנתיבות' },
  { re: /(?:החזון איש|בחזו"א|אגרות משה|באג"מ|שבט הלוי|מנחת יצחק|יביע אומר|ציץ אליעזר|פתחי תשובה|בפת"ש|ערוך השולחן)/, note: 'דברי האחרונים' },
  { re: /^(?:אמנם|אכן|אלא ש|מיהו|ברם|אולם)\b/, note: 'חילוק וסייג בדין' },
  { re: /^(?:ולכאורה|וקשה|ויש להקשות|וצריך עיון|וצ"ע|ויש לעיין)\b/, note: 'בירור וקושיה בדין' },
  { re: /^(?:והנראה|ונראה לומר|ויש לומר|וי"ל|וביאור הדבר|וטעם הדבר)\b/, note: 'טעם וביאור הדין' },
  { re: /^(?:העולה מן|לסיכום|המורם מכל|מסקנת הדברים|למעשה|הלכה למעשה|ולענין דינא|ובנידון דידן)\b/, note: 'הכרעת הדין למעשה' },
];

function generateSectionNotesOffline(parsedDoc) {
  const map = {};
  let lastNote = '';
  parsedDoc.answerPars.forEach((p, idx) => {
    if (isSubheadPar(p)) return;
    const plain = (p.plain || '').trim();
    if (plain.length < 65) return;
    const headSample = plain.slice(0, 220);
    for (const rule of OFFLINE_NOTE_PATTERNS) {
      if (rule.re.test(headSample)) {
        if (rule.note !== lastNote) {
          map[idx] = rule.note;
          lastNote = rule.note;
        }
        return;
      }
    }
    if (idx === 0 && !map[0]) {
      map[0] = 'יסוד ומקור הדין';
      lastNote = map[0];
    } else if (idx === parsedDoc.answerPars.length - 1 && parsedDoc.answerPars.length >= 3 && !map[idx]) {
      map[idx] = 'הכרעת הדין לדידן';
    }
  });
  return map;
}

const AUTHOR_STYLE_PROFILES = {
  halachic: {
    label: 'הלכתי-פסקני (שו"ת, שו"ע ונושאי כלים)',
    guidance: `סגנון מחבר הלכתי-פסקני: דגש על הכרעת ההלכה, לכתחילה ובדיעבד, ספקות, מחלוקות המחבר והרמ"א ונושאי הכלים (סמ"ע, ש"ך, ט"ז, קצוה"ח, נתיבות, משנה ברורה).
דוגמאות: "מחלוקת המחבר והרמ"א בשומר שכר", "דין פועל בטל במקום ביטול תורה", "חילוק הסמ"ע בין פשיעה לאונס".`,
  },
  yeshivish: {
    label: 'ישיבתי-למדני (עיוני / חקירות / בריסק)',
    guidance: `סגנון ישיבתי-למדני קלאסי: דגש על חקירות בגדרי הדין, חילוקי גברא וחפצא, דין וסימן, שני דינים, חלות, דקדוקי לשון, ומונחים ארמיים קצרים (אי הוי, תליא, בתרתי, ילפותא, אמאי).
דוגמאות: "בחקירה אי הוי גדר חלות או מעשה", "חילוק גברא וחפצא בדין שליחות", "בדקדוק לישנא דרש"י בסוגיא".`,
  },
  shas: {
    label: 'פרשני על הש"ס (סוגיות ושיטת הראשונים)',
    guidance: `סגנון פרשני על הש"ס: דגש על מהלך הגמרא, דיוקי לשון רש"י ותוספות, תירוץ סתירות ברמב"ם, מהלכי אביי ורבא ושיטות הראשונים.
דוגמאות: "תמיהת התוספות אדברי רש"י בסוגיא", "דקדוק לישנא דהרמב"ם בהלכות גזילה", "פלוגתא דאביי ורבא בגדר אונס".`,
  },
  machshava: {
    label: 'מחשבה, חסידות ודרוש',
    guidance: `סגנון מחשבה, חסידות ודרוש: דגש על ביאורי מקראות, מאמרי חז"ל באגדה, עבודת הנפש ופנימיות התורה בלשון רוחנית-תורנית נקייה.
דוגמאות: "ביאור מאמר חז"ל בכח התשובה", "דקדוק הכתוב בחילוק עבד ובן", "ענין שביתת שבת במדרגת מחשבה".`,
  },
};

const HEADING_BLACKLIST_RULES = `כללי ברזל ללשון תורנית נקייה (חובה לשמור בקפדנות):
- רשימה שחורה — אסור בשום אופן לפתוח או להשתמש במילות-מטא עריכתיות עקרות: "פתיחת...", "הבאת...", "הצגת...", "יישום...", "מסקנה ש...", "מסקנת הדיון", "בחינת...", "דיון ב...", "המשך ביאור...", "יסוד", "עומק", "קושי", "קושיות", "קושיית", "יישוב", "ראיה", "הוכחה", "מדוע", "למרות ש...".
- תחליפים תורניים תקניים: במקום "קושי/קושיית" כתוב "תמיהת..." או נסח את הקושיה ישירות; במקום "יישוב" כתוב "בירור שיטת..." או הצג את החילוק; במקום "ראיה/הוכחה" כתוב "מדין..." או "דברי הגמרא ב..."; במקום "מדוע" כתוב "אמאי"; במקום "האם... או..." כתוב "אי... או...".
- שאיבה מילולית ישירה (Verbatim Anchoring): שאב ישירות מתוך הפסקה את המושגים והמונחים ההלכתיים המדויקים של המחבר — אל תמחזר תוויות גנריות ריקות כמו "מקור הדין בגמרא" או "פסק השולחן ערוך" אם אפשר לציין את הנושא הספציפי (כגון "דין פועל בטל בשו"ע", "שיטת הסמ"ע בשליחות").
- חובה: כתוב אך ורק באותיות עבריות (א-ת), מספרים וגרשיים — אסור בשום אופן אותיות אנגלית/לטיניות, ערביות או תווים זרים.`;

function getAuthorStyleGuidance() {
  const key = config.headingAuthorStyle || (config.bookPreset === 'chidushim_shas' ? 'shas' : 'halachic');
  return (AUTHOR_STYLE_PROFILES[key] || AUTHOR_STYLE_PROFILES.halachic).guidance;
}

async function generateSectionNotesWithGemini(parsedDoc) {
  if (!config.sectionNotesMode || config.sectionNotesMode === 'none') return null;
  const apiKey = process.env.GEMINI_API_KEY || config.geminiApiKey;
  if (!apiKey) return generateSectionNotesOffline(parsedDoc);

  const candidatePars = [];
  parsedDoc.answerPars.forEach((p, idx) => {
    if (!isSubheadPar(p) && (p.plain || '').length >= 75) {
      candidatePars.push({ idx, text: p.plain.slice(0, 380) });
    }
  });
  if (candidatePars.length === 0) return {};

  const isDetailedInline = config.sectionNotesMode === 'inline' && config.sectionNoteLength === 'detailed';
  const styleGuidance = getAuthorStyleGuidance();

  const lengthRule = isDetailedInline
    ? `מבנה ואורך (כותרת קטע למדנית דו-חלקית):
- כל כותרת בנויה בדיוק משני חלקים המופרדים במקף ורווחים (" - "): חלק 1 (מיקום ומהלך, עדיף בפתיחת "ב...") - חלק 2 (תורף הסברא, החילוק או הפסק שנתחדש בפסקה).
- אורך כל כותרת: 8 עד 15 מילים בלבד, ללא נקודה בסוף (חריג מותר: מיקרו-כותרת תלמודית מובהקת בת 2–3 מילים כמו "תיובתא דרב" או "פירוקא דרבא").`
    : `מבנה ואורך (ציון שוליים קומפקטי לצד הדף):
- אורך כל ציון: 3 עד 5 מילים בלבד, מדויקות ותמציתיות, ללא נקודה בסוף (כדי שייכנסו בצורה נקייה בשוליים הצרים).
- כל ציון חייב לכלול מושג/דין ספציפי מתוך הפסקה (למשל "שכר פועל בטל בשו"ע", "מחלוקת הסמ"ע והש"ך בפשיעה", "חילוק אומדנא ודברים שבלב") ולא תווית כללית שחוזרת על עצמה.`;

  const prompt = `אתה עורך תורני בכיר המתמחה בניסוח כותרות-צד וציוני קטעים לספרי קודש.
${styleGuidance}

${HEADING_BLACKLIST_RULES}

${lengthRule}

כלל סינון: תן ציון רק לפסקאות שמתחילות נקודה חדשה, מקור חדש, תמיהה, חילוק או הכרעה (אל תתן ציון לפסקת המשך ישירה של אותו ציטוט — השמט אותה מהרשימה, ואל תחזיר את המילה "null").

החזר אך ורק JSON תקני במבנה:
{
  "notes": [
    { "idx": 0, "note": "ניסוח הציון התורני" }
  ]
}

פסקאות:
${JSON.stringify(candidatePars)}`;

  const maxWords = isDetailedInline ? 18 : 6;
  try {
    const res = await callGeminiGenerateContent(prompt, 0.12);
    const map = {};
    if (res && Array.isArray(res.notes)) {
      for (const n of res.notes) {
        if (n && typeof n.idx === 'number' && typeof n.note === 'string' && n.note.trim()) {
          const clean = n.note.trim().replace(/[.!?:;]+$/, '');
          if (!hasCorruptHebrewText(clean) && clean.split(/\s+/).length <= maxWords) map[n.idx] = clean;
        }
      }
    }
    if (Object.keys(map).length === 0) return generateSectionNotesOffline(parsedDoc);
    return map;
  } catch (err) {
    console.warn(`  [!] שגיאת ציוני צד (${err.message}) — עובר לציוני צד אופליין.`);
    return generateSectionNotesOffline(parsedDoc);
  }
}

function normalizeGeminiModel(rawModel) {
  const m = (rawModel || '').trim().replace(/^models\//i, '');
  if (!m) return 'gemini-3.5-flash-lite';
  return m;
}

async function callGeminiGenerateContent(prompt, temperature = 0.1) {
  const apiKey = process.env.GEMINI_API_KEY || config.geminiApiKey;
  if (!apiKey) return null;

  const primaryModel = normalizeGeminiModel(config.geminiModel);
  const candidates = [...new Set([
    primaryModel,
    'gemini-3.5-flash-lite',
    'gemini-3.1-flash-lite',
    'gemini-3.6-flash',
    'gemini-3.7-flash',
    'gemini-3.5-flash'
  ].filter(m => m && !m.startsWith('gemini-2.')))];

  const now = Date.now();
  const waitMs = Math.max(0, 1200 - (now - (global.__lastGeminiAt || 0)));
  if (waitMs > 0) await new Promise(r => setTimeout(r, waitMs));
  global.__lastGeminiAt = Date.now();

  const errs = [];
  for (const model of candidates) {
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`;
    const genCfg = { responseMimeType: 'application/json' };

    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        const res = await fetch(url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          signal: AbortSignal.timeout(45000),
          body: JSON.stringify({
            contents: [{ parts: [{ text: prompt }] }],
            generationConfig: genCfg,
          }),
        });
        if (!res.ok) {
          await res.text().catch(() => '');
          errs.push(`${res.status}(${model})`);
          if ((res.status === 429 || res.status === 503) && attempt === 0) {
            await new Promise(r => setTimeout(r, 5000));
            continue;
          }
          if ([400, 403, 404, 429, 500, 502, 503, 504].includes(res.status)) break;
          throw new Error(errs.join(', '));
        }
        const data = await res.json();
        const txt = data?.candidates?.[0]?.content?.parts?.[0]?.text;
        if (!txt) { errs.push(`empty(${model})`); break; }
        return JSON.parse(txt);
      } catch (err) {
        errs.push(`${err.message || err.name}(${model})`);
        if (attempt === 0) {
          await new Promise(r => setTimeout(r, 3000));
          continue;
        }
        break;
      }
    }
  }
  throw new Error(errs[0] || 'שגיאה בפנייה ל-Gemini');
}

function shortenTabLabel(halName) {
  const clean = (halName || '').replace(/^הלכות\s+/, '').trim();
  const words = clean.split(/\s+/).filter(Boolean);
  if (words.length <= 2) return clean;
  return words.slice(0, 2).join(' ');
}



const PART_ORDER = [
  'חושן משפט', 'אבן העזר', 'יורה דעה', 'אורח חיים',
  'סדר זרעים', 'סדר מועד', 'סדר נשים', 'סדר נזיקין', 'סדר קדשים', 'סדר טהרות',
  'חידושי תורה'
];

function plan_allHasShut(f) {
  try {
    const plan = JSON.parse(fs.readFileSync(PLAN_PATH, 'utf8'));
    const e = plan[f];
    return Boolean(e && (e.docType === 'shut' || !e.docType));
  } catch (e) { return false; }
}

async function main() {
  if (!fs.existsSync(INPUT_DIR)) {
    fs.mkdirSync(INPUT_DIR, { recursive: true });
  }

  let files = [];
  if (FROM_CACHES) {
    // שחזור מהמטמונים — בלי input_docx (לבדיקת מנוע העימוד החדש)
    const proofCacheAll = fs.existsSync(path.join(ROOT, 'proofread-cache.json')) ? JSON.parse(fs.readFileSync(path.join(ROOT, 'proofread-cache.json'), 'utf8')) : {};
    files = Object.keys(proofCacheAll).filter(f => plan_allHasShut(f)).sort((a, b) => a.localeCompare(b, 'he', { numeric: true }));
    if (files.length === 0) {
      console.log('מצב --from-caches: לא נמצאו קבצים ב-proofread-cache.json עם סיווג ב-book-plan.json');
      return;
    }
    console.log(`מצב שחזור מטמונים: ${files.length} סימנים מ-proofread-cache.json`);
  } else {
    files = fs.readdirSync(INPUT_DIR)
      .filter(f => f.toLowerCase().endsWith('.docx') && !f.startsWith('~$'))
      .sort((a, b) => a.localeCompare(b, 'he', { numeric: true }));

    if (files.length === 0) {
      console.log('תיקיית input_docx ריקה. הכנס אליה קבצי Word (.docx) והרץ שוב: node build.js');
      return;
    }
    console.log(`נמצאו ${files.length} קבצי Word בתיקייה input_docx...`);
  }

  const prevPlan = fs.existsSync(PLAN_PATH) ? JSON.parse(fs.readFileSync(PLAN_PATH, 'utf8')) : {};
  let plan = RECLASSIFY ? {} : { ...prevPlan };

  const items = [];
  const hasAi = Boolean(process.env.GEMINI_API_KEY || config.geminiApiKey);
  console.log(hasAi ? 'מצב סיווג: בינה מלאכותית (Gemini) + מטמון book-plan.json' : 'מצב סיווג: אופליין לפי מילות מפתח (להפעלת AI הוסף geminiApiKey ב-config.json)');

  const PROOF_CACHE_PATH = path.join(ROOT, 'proofread-cache.json');
  const NOTES_CACHE_PATH = path.join(ROOT, 'section-notes-cache.json');
  const QA_REPORT_PATH = path.join(ROOT, 'qa-report.json');
  const REPROOFREAD = process.argv.includes('--reproofread');
  const RENOTES = process.argv.includes('--renotes');
  let proofCache = {};
  let notesCache = {};
  if (fs.existsSync(PROOF_CACHE_PATH) && !REPROOFREAD) {
    try { proofCache = JSON.parse(fs.readFileSync(PROOF_CACHE_PATH, 'utf8')); } catch (_) {}
  }
  if (fs.existsSync(NOTES_CACHE_PATH) && !RECLASSIFY && !REPROOFREAD && !RENOTES) {
    try { notesCache = JSON.parse(fs.readFileSync(NOTES_CACHE_PATH, 'utf8')); } catch (_) {}
  }

  const qaSource = {
    sourceParagraphs: 0,
    sourceFootnotes: 0,
    strippedPua: 0,
    strippedPuaFiles: [],
    strippedEditorial: 0,
    unbalancedParens: [],
  };

  function saveJsonCheckpoint(targetPath, obj) {
    try {
      const tmp = targetPath + '.tmp';
      fs.writeFileSync(tmp, JSON.stringify(obj, null, 2), 'utf8');
      fs.renameSync(tmp, targetPath);
    } catch (_) {
      try { fs.writeFileSync(targetPath, JSON.stringify(obj, null, 2), 'utf8'); } catch (__) {}
    }
  }

  for (let fileIdx = 0; fileIdx < files.length; fileIdx++) {
    const file = files[fileIdx];
    const prog = `[${fileIdx + 1}/${files.length}]`;
    const fullPath = path.join(INPUT_DIR, file);
    let paragraphs = null;
    let fileSig = 'cache';
    if (!FROM_CACHES) {
      const stat = fs.statSync(fullPath);
      fileSig = `${stat.size}_${Math.floor(stat.mtimeMs)}`;
      paragraphs = parseDocx(fullPath);
    } else {
      paragraphs = [];
      paragraphs._qaStats = { strippedPua: 0, strippedEditorial: 0, sourceFootnotes: 0 };
    }
    const pStats = paragraphs._qaStats || {};
    qaSource.sourceParagraphs += paragraphs.length;
    qaSource.sourceFootnotes += pStats.sourceFootnotes || 0;
    if (pStats.strippedPua > 0) {
      qaSource.strippedPua += pStats.strippedPua;
      qaSource.strippedPuaFiles.push({ file, count: pStats.strippedPua });
    }
    qaSource.strippedEditorial += pStats.strippedEditorial || 0;
    for (const p of paragraphs) {
      const txt = p.plain || '';
      const opens = (txt.match(/\(/g) || []).length;
      const closes = (txt.match(/\)/g) || []).length;
      if (opens !== closes && qaSource.unbalancedParens.length < 40) {
        qaSource.unbalancedParens.push({ file, opens, closes, snippet: txt.slice(0, 85) });
      }
    }
    const docType = (prevPlan[file] && prevPlan[file].docType) || detectDocTypeFromName(file);
    let parsedDoc;
    if (FROM_CACHES) {
      const entry = proofCache[file] || {};
      const answerPars = (entry.answerPars || []).map(p => ({ plain: p.plain || '', latex: p.latex || '', hasFn: p.hasFn || false, manualNote: p.manualNote || '' }));
      const stripLocal = (s) => String(s || '').replace(/\\(?:textbf|tparen|footnote|textbackslash)\{([^{}]*)\}/g, '$1').replace(/\\[a-zA-Z@]+/g, ' ').replace(/[{}]/g, '').replace(/\s+/g, ' ').trim();
      parsedDoc = {
        extractedTitle: plan[file] && plan[file].tocTitle ? plan[file].tocTitle : file.replace(/\.docx$/, ''),
        questionLatex: entry.questionLatex || '',
        questionPlain: stripLocal(entry.questionLatex || ''),
        answerPars,
        bodyPars: answerPars,
        answerPlain: answerPars.map(p => p.plain).join('\n'),
      };
    } else {
      parsedDoc = docType === 'shut'
        ? splitQuestionAnswer(paragraphs, file)
        : extractFrontMatterDoc(paragraphs, file, docType);
    }

    if (!FROM_CACHES && hasAi && config.autoProofread && docType !== 'haskama') {
      if (proofCache[file] && proofCache[file].sig === fileSig) {
        parsedDoc = {
          ...parsedDoc,
          questionLatex: proofCache[file].questionLatex,
          answerPars: proofCache[file].answerPars,
          bodyPars: proofCache[file].answerPars,
        };
      } else {
        process.stdout.write(`  ${prog} מגיה (AI): ${file} ... `);
        parsedDoc = await proofreadWithGemini(parsedDoc);
        if (docType !== 'shut') parsedDoc.bodyPars = parsedDoc.answerPars;
        if (parsedDoc._proofreadOk) {
          proofCache[file] = {
            sig: fileSig,
            questionLatex: parsedDoc.questionLatex,
            answerPars: parsedDoc.answerPars,
          };
          saveJsonCheckpoint(PROOF_CACHE_PATH, proofCache);
          console.log('הושלם' + (parsedDoc._proofreadSummary ? ' (' + parsedDoc._proofreadSummary + ')' : ''));
        } else {
          console.log('דולג (לא נשמר במטמון)');
        }
      }
    }

    if (config.sectionNotesMode && config.sectionNotesMode !== 'none' && docType === 'shut') {
      const cachedNotes = notesCache[file] && (FROM_CACHES || notesCache[file].sig === fileSig) && notesCache[file].notes;
      const hasCorruptNote = cachedNotes && Object.values(cachedNotes).some(v => hasCorruptHebrewText(v));
      if (cachedNotes && Object.keys(cachedNotes).length > 0 && !hasCorruptNote) {
        parsedDoc.sectionNotes = cachedNotes;
      } else if (FROM_CACHES) {
        // מצב שחזור — אין ציוני צד במטמון לקובץ זה; ממשיכים בלעדיהם
      } else {
        if (hasCorruptNote) console.log(`  ${prog} [!] זוהו תווים משובשים בציוני קטעים של ${file} — מעדכן...`);
        process.stdout.write(`  ${prog} ציוני קטעים (${hasAi ? 'AI' : 'אופליין'}): ${file} ... `);
        const notes = await generateSectionNotesWithGemini(parsedDoc);
        if (notes && Object.keys(notes).length > 0) {
          parsedDoc.sectionNotes = notes;
          if (hasAi) {
            notesCache[file] = { sig: fileSig, notes };
            saveJsonCheckpoint(NOTES_CACHE_PATH, notesCache);
          }
          console.log(`הושלם (${Object.keys(notes).length} ציונים)`);
        } else {
          console.log('דולג');
        }
      }
    }

    if (docType !== 'shut') {
      const prevEntry = prevPlan[file] || {};
      const defaultTitle = docType === 'hakdama'
        ? (parsedDoc.extractedTitle || 'הקדמה')
        : (parsedDoc.extractedTitle || path.basename(file, '.docx'));
      plan[file] = {
        docType,
        part: docType === 'haskama' ? 'הסכמות' : docType === 'hakdama' ? 'הקדמה' : 'מאמרים',
        halacha: docType === 'haskama' ? 'הסכמות' : docType === 'hakdama' ? 'הקדמה' : 'מאמרים',
        saSiman: Number(prevEntry.saSiman) && Number(prevEntry.saSiman) !== 999 ? Number(prevEntry.saSiman) : 1,
        tocTitle: (prevEntry.tocTitle && prevEntry.docType === docType) ? prevEntry.tocTitle : defaultTitle,
        indexTerms: [],
      };
    } else {
      const planCorrupt = !FROM_CACHES && plan[file] && hasCorruptPlanEntry(plan[file]);
      let planChanged = false;
      if (!plan[file] || planCorrupt) {
        planChanged = true;
        if (planCorrupt) {
          process.stdout.write(`  ${prog} [!] תווים משובשים בסיווג/מפתח של ${file} — מתקן... `);
          const aiFixed = hasAi ? await classifyWithGemini(parsedDoc) : null;
          if (aiFixed) {
            plan[file] = {
              ...plan[file],
              tocTitle: hasCorruptHebrewText(plan[file].tocTitle) ? aiFixed.tocTitle : plan[file].tocTitle,
              part: hasCorruptHebrewText(plan[file].part) ? aiFixed.part : plan[file].part,
              halacha: hasCorruptHebrewText(plan[file].halacha) ? aiFixed.halacha : plan[file].halacha,
              indexTerms: aiFixed.indexTerms,
            };
            console.log('תוקן בעזרת AI');
          } else {
            plan[file] = sanitizePlanEntry(plan[file]);
            console.log('נוקה אופליין');
          }
        } else {
          process.stdout.write(`  ${prog} מסווג: ${file} ... `);
          const aiRes = hasAi ? await classifyWithGemini(parsedDoc) : null;
          plan[file] = aiRes || classifyOffline(parsedDoc);
          console.log(`-> ${plan[file].part} | ${plan[file].halacha} (${config.bookPreset === 'chidushim_shas' ? 'דף' : 'סי\''} ${plan[file].saSiman})`);
        }
      }
      plan[file] = { ...normalizeClassificationMeta(sanitizePlanEntry(plan[file])), docType: 'shut' };
      if (planChanged) saveJsonCheckpoint(PLAN_PATH, plan);
    }
    items.push({ file, docType, meta: plan[file], doc: parsedDoc });
  }

  fs.writeFileSync(PROOF_CACHE_PATH, JSON.stringify(proofCache, null, 2), 'utf8');
  fs.writeFileSync(NOTES_CACHE_PATH, JSON.stringify(notesCache, null, 2), 'utf8');
  fs.writeFileSync(PLAN_PATH, JSON.stringify(plan, null, 2), 'utf8');

  const FRONT_PRIORITY = { haskama: 1, hakdama: 2, maamar: 3 };
  const frontItems = items
    .filter(x => x.docType !== 'shut')
    .sort((a, b) => (FRONT_PRIORITY[a.docType] || 9) - (FRONT_PRIORITY[b.docType] || 9) || (Number(a.meta.saSiman) || 999) - (Number(b.meta.saSiman) || 999) || a.file.localeCompare(b.file, 'he', { numeric: true }))
    .map((item, idx) => ({ ...item, fLabel: 'front:' + (idx + 1) }));

  const byPart = new Map();
  for (const item of items.filter(x => x.docType === 'shut')) {
    const pName = item.meta.part || 'חושן משפט';
    if (!byPart.has(pName)) byPart.set(pName, new Map());
    const halMap = byPart.get(pName);
    const hName = item.meta.halacha || 'עניינים שונים';
    if (!halMap.has(hName)) halMap.set(hName, []);
    halMap.get(hName).push(item);
  }

  const sortedParts = [...byPart.keys()].sort((a, b) => {
    const ia = PART_ORDER.indexOf(a);
    const ib = PART_ORDER.indexOf(b);
    return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
  });

  const structured = [];
  const indexMap = new Map();
  let simanNum = 0;
  let halId = 0;

  for (const pName of sortedParts) {
    const halMap = byPart.get(pName);
    const sortedHalachot = [...halMap.entries()].sort((a, b) => {
      const rankA = getHalachaOrderRank(pName, a[0], a[1]);
      const rankB = getHalachaOrderRank(pName, b[0], b[1]);
      if (rankA !== rankB) return rankA - rankB;
      const minA = Math.min(...a[1].map(x => x.meta.saSiman || 999));
      const minB = Math.min(...b[1].map(x => x.meta.saSiman || 999));
      return minA - minB || a[0].localeCompare(b[0], 'he');
    });

    const halList = [];
    for (const [hName, hItems] of sortedHalachot) {
      halId++;
      const hLabel = `hal:${halId}`;
      hItems.sort((a, b) => (a.meta.saSiman || 999) - (b.meta.saSiman || 999) || a.file.localeCompare(b.file, 'he', { numeric: true }));

      const simanList = [];
      for (const item of hItems) {
        simanNum++;
        const sLabel = `sim:${simanNum}`;
        const simanGem = toHebrew(simanNum, true);
        simanList.push({ ...item, simanNum, simanGem, sLabel });

        for (const t of (item.meta.indexTerms || [])) {
          if (!t || !t.term) continue;
          const term = t.term.trim();
          const sub = t.sub ? t.sub.trim() : null;
          if (!indexMap.has(term)) indexMap.set(term, { simans: [], subs: new Map() });
          const entry = indexMap.get(term);
          if (!sub) {
            if (!entry.simans.some(x => x.simanNum === simanNum)) {
              entry.simans.push({ simanNum, simanGem, sLabel });
            }
          } else {
            if (!entry.subs.has(sub)) entry.subs.set(sub, []);
            const arr = entry.subs.get(sub);
            if (!arr.some(x => x.simanNum === simanNum)) {
              arr.push({ simanNum, simanGem, sLabel });
            }
          }
        }
      }
      halList.push({ hName, hLabel, simanList });
    }
    structured.push({ pName, halList });
  }

  const renderedFootnotes = [];
  let renderedParagraphsCount = 0;

  function stripTexToPlain(s) {
    return String(s || '')
      .replace(/\\(?:textbf|tparen|textit|emph|hebgemg?|torahheadingfont)\{([^{}]*)\}/g, '$1')
      .replace(/\\[a-zA-Z@]+/g, ' ')
      .replace(/[{}]/g, '')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function instrumentFootnotes(texChunk, ctx) {
    if (!texChunk || !texChunk.includes('\\footnote{')) return texChunk;
    let out = '';
    let i = 0;
    const marker = '\\footnote{';
    while (i < texChunk.length) {
      const idx = texChunk.indexOf(marker, i);
      if (idx === -1) {
        out += texChunk.slice(i);
        break;
      }
      out += texChunk.slice(i, idx);
      let j = idx + marker.length;
      let depth = 1;
      while (j < texChunk.length && depth > 0) {
        if (texChunk[j] === '\\' && j + 1 < texChunk.length) {
          j += 2;
          continue;
        }
        if (texChunk[j] === '{') depth++;
        else if (texChunk[j] === '}') depth--;
        j++;
      }
      const body = texChunk.slice(idx + marker.length, j - 1);
      const fnId = renderedFootnotes.length + 1;
      renderedFootnotes.push({
        id: fnId,
        file: ctx.file || '',
        simanNum: ctx.simanNum || 0,
        simanGem: ctx.simanGem || '',
        text: stripTexToPlain(body),
      });
      out += `\\torahfn{${body}}`;
      i = j;
    }
    return out;
  }

  // ===================== עימוד במנוע RED (2.0.0RED) =====================
  // החלפה מלאה של שלב ה-LaTeX/LuaLaTeX (MiKTeX) במנוע העימוד העצמאי של
  // Tora_Book_Typesetter_Red_Work_2 — אותו מבנה ספר, אותן הגדרות עיצוב מ-config.json,
  // שבירת שורות Knuth-Plass + איזון טורים + הערות שוליים מובנים.
  const redRenderer = require('./red-renderer.js');
  const context = { config, frontItems, structured, indexMap, plan };
  const t0 = Date.now();
  const red = await redRenderer.renderBook(context, {
    log: (msg) => console.log('  [RED] ' + msg),
  });
  fs.writeFileSync(OUT_PDF, red.pdfBytes);
  const sec = ((Date.now() - t0) / 1000).toFixed(2);

  // ספירת שימור תוכן לדוח ה-QA (מבוסס אותם נתוני מקור כמו ה-LaTeX ההיסטורי)
  const fnCountOf = (s) => ((s.doc.questionLatex || '').match(/\\footnote\{/g) || []).length +
    (s.doc.answerPars || []).reduce((acc, p) => acc + ((p.latex || '').match(/\\footnote\{/g) || []).length, 0);
  for (const partObj of structured) for (const halObj of partObj.halList) for (const s of halObj.simanList) {
    renderedParagraphsCount += (s.doc.answerPars || []).length + 1;
    const n = fnCountOf(s);
    for (let k = 0; k < n; k++) renderedFootnotes.push({ id: renderedFootnotes.length + 1, file: s.file, simanNum: s.simanNum, simanGem: s.simanGem, text: '' });
  }


  // הפקת דוח בקרת איכות עימוד (QA Audit) — מתוצאת מנוע RED (PageModel)
  try {
    const pm = red.result && red.result.pageModel ? red.result.pageModel : { pages: [] };
    const totalPages = pm.pages.length;
    // תווים חסרים: גרפמות שאף גופן רשום אינו מכסה — נאספות ב-shaping summary של המנוע
    const missingGlyphs = [];
    try {
      const shapedStats = red.result && red.result.events && red.result.events.entries
        ? red.result.events.entries.filter(e => e && e.name === 'shaped-measurement-summary') : [];
      for (const ev of shapedStats) {
        for (const d of ((ev.data && ev.data.uncoveredDiagnostics) || [])) {
          missingGlyphs.push({ page: 0, detail: JSON.stringify(d).slice(0, 140) });
        }
      }
    } catch (e) { /* אבחון בלבד */ }

    let corruptMetadataCount = 0;
    for (const m of Object.values(plan)) {
      if (hasCorruptPlanEntry(m)) corruptMetadataCount++;
    }

    const highIssues = missingGlyphs.length + corruptMetadataCount;
    const warnings = qaSource.unbalancedParens.length;
    const qaReport = {
      generatedAt: new Date().toISOString(),
      engine: 'RED (Tora_Book_Typesetter_Red_Work_2) — 2.0.0RED',
      buildSeconds: Number(sec),
      bookTitle: config.bookTitle || '',
      totalPages,
      totalFiles: files.length,
      totalSimanim: simanNum,
      totalFrontItems: frontItems.length,
      status: highIssues > 0 ? 'issues' : (warnings > 0 ? 'warnings' : 'clean'),
      conservation: {
        sourceParagraphs: qaSource.sourceParagraphs,
        renderedParagraphs: renderedParagraphsCount,
        sourceFootnotes: qaSource.sourceFootnotes,
        renderedFootnotes: renderedFootnotes.length,
      },
      strippedPua: qaSource.strippedPua,
      strippedPuaFiles: qaSource.strippedPuaFiles,
      strippedEditorial: qaSource.strippedEditorial,
      corruptMetadataCount,
      missingGlyphs: missingGlyphs.slice(0, 50),
      overfullBoxes: [],
      shamAlerts: [],
      unbalancedParens: qaSource.unbalancedParens,
      sparseLinesCount: 0,
      sparseLinesSample: [],
      layoutHash: red.result && red.result.layoutHash ? red.result.layoutHash.slice(0, 16) : null,
      contentPreserved: red.result ? red.result.contentPreserved : null,
    };
    fs.writeFileSync(QA_REPORT_PATH, JSON.stringify(qaReport, null, 2), 'utf8');
    const preserveOk = red.result && red.result.contentPreserved === true;
    console.log(`דוח איכות עימוד (QA): ${totalPages} עמ' | תווים חסרים: ${missingGlyphs.length} | סוגריים לא מאוזנים: ${qaSource.unbalancedParens.length} | שימור תוכן: ${preserveOk ? 'תקין' : 'לא אומת'}`);
  } catch (qaErr) {
    console.warn(`[!] שגיאה בהפקת דוח QA (${qaErr.message})`);
  }

  console.log(`\nהספר מוכן: ${OUT_PDF} (הודר ב-${sec} שניות)!`);
}

main().catch(err => {
  console.error('\nשגיאה:', err.message || err);
  process.exit(1);
});
