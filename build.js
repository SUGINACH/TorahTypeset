function findLocalLua(baseDir) {
  if (!fs.existsSync(baseDir)) return null;
  const stack = [baseDir];
  while (stack.length) {
    const dir = stack.pop();
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, ent.name);
      if (ent.isDirectory()) stack.push(full);
      else if (ent.isFile() && ent.name.toLowerCase() === 'lualatex.exe') return full;
    }
  }
  return null;
}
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
const OUT_TEX = path.join(ROOT, 'book.tex');
const OUT_PDF = path.join(ROOT, 'book.pdf');

const DEFAULT_CONFIG = {
  bookPreset: 'shut_cm',
  bookTitle: 'מעט צרי',
  subtitle: 'עיונים וביאורים וברורי דין בשו"ע חושן משפט',
  author: 'אליהו הכהן כץ',
  pageSize: 'b5_jis',
  fontName: 'Livorna',
  fontSize: '12pt',
  columns: 2,
  lineSpacingFactor: 1.36,
  windowStyle: true,
  columnSepCm: 0.65,
  footnoteNumbering: 'running',
  footnoteGershayim: false,
  footnoteFontSizePt: 8.5,
  footnoteRuleWidthPct: 35,
  pageNote: '',
  showPageNote: true,
  copyrightText: 'כל הזכויות שמורות ל: המחשב שלי 7416347@gmail.com',
  showCopyrightFooter: false,
  primaryPart: 'חושן משפט',
  strictPrimaryPart: true,
  autoProofread: true,
  geminiApiKey: '',
  geminiModel: 'gemini-2.5-flash',
};

if (!fs.existsSync(CONFIG_PATH)) {
  fs.writeFileSync(CONFIG_PATH, JSON.stringify(DEFAULT_CONFIG, null, 2), 'utf8');
}

const config = { ...DEFAULT_CONFIG, ...JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8')) };
const RECLASSIFY = process.argv.includes('--reclassify');

const xmlParser = new XMLParser({
  preserveOrder: true,
  ignoreAttributes: false,
  attributeNamePrefix: '@_',
  trimValues: false,
  parseTagValue: false,
});

// --- המרת מספרים לגימטריה עברית (לשימוש בצד JS) ---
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

// --- בריחת תווים מיוחדים ל-LaTeX ---
function escapeLatex(str) {
  if (!str) return '';
  return str
    .replace(/\\/g, '\\textbackslash{}')
    .replace(/([#$%&_{}])/g, '\\$1')
    .replace(/\^/g, '\\textasciicircum{}')
    .replace(/~/g, '\\textasciitilde{}');
}

// הקטנת סוגריים אוטומטית (מראי מקומות) בצורה בטוחה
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

// --- זיהוי אוטומטי של קבצי הפונט בתיקיית fonts ---
function buildFontSpecCommand() {
  const fontName = config.fontName || 'Livorna';
  if (fs.existsSync(FONTS_DIR)) {
    const fontFiles = fs.readdirSync(FONTS_DIR).filter(f => /\.(ttf|otf)$/i.test(f));
    const matching = fontFiles.filter(f => f.toLowerCase().includes(fontName.toLowerCase()));
    const candidates = matching.length > 0 ? matching : fontFiles;

    if (candidates.length > 0) {
      const boldFile = candidates.find(f => /bold|bd|heavy|black|\bb\b/i.test(f));
      const regFile = candidates.find(f => f !== boldFile && !/italic|oblique/i.test(f)) || candidates[0];
      const opts = [
        'Path=./fonts/',
        'Script=Hebrew',
        'Renderer=HarfBuzz',
        boldFile ? `BoldFont=${boldFile}` : 'AutoFakeBold=2.2',
      ];
      return `\\babelfont{rm}[${opts.join(', ')}]{${regFile}}`;
    }
  }
  return `\\babelfont{rm}[Script=Hebrew, Renderer=HarfBuzz, AutoFakeBold=2.2]{${fontName}}`;
}

// --- קריאת קובץ Word (.docx) כולל הדגשות והערות שוליים ---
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

  for (const seg of merged) {
    if (seg.type === 'fn') {
      hasFn = true;
      latex += `\\footnote{${seg.text}}`;
    } else {
      plain += seg.text;
      const esc = styleParensInLatex(escapeLatex(seg.text));
      if (seg.bold && seg.text.trim().length > 0) {
        const m = esc.match(/^(\s*)([\s\S]*?)(\s*)$/);
        latex += `${m[1]}\\textbf{${m[2]}}${m[3]}`;
      } else {
        latex += esc;
      }
    }
  }

  plain = plain.replace(/\s+/g, ' ').trim();
  latex = latex.replace(/\s+/g, ' ').trim();
  return { plain, latex, hasFn };
}

function parseDocx(filePath) {
  const zip = new AdmZip(filePath);
  const footnotesMap = {};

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

  if (bodyNode) {
    for (const child of bodyNode['w:body']) {
      if (child['w:p']) {
        const res = extractParagraphRuns(child['w:p'], footnotesMap);
        if (res.plain.length > 0) paragraphs.push(res);
      }
    }
  }

  return paragraphs;
}

// --- הפרדת שאלה ותשובה מקובץ Word ---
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
      answerPars.push({ plain: aFirstPlain, latex: aFirstLatex, hasFn: paragraphs[aIdx].hasFn });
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
    if (aFirstPlain) answerPars.push({ plain: aFirstPlain, latex: aFirstLatex, hasFn: paragraphs[aIdx].hasFn });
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

  // ניקוי הדגשות כפולות בתוך תיבת השאלה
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

// --- עיצוב פסקה בודדת ל-LaTeX: כותרת משנה ממורכזת או פסקת "חלון" (2 שורות) ---
function isSubheadPar(par) {
  if (par.hasFn) return false;
  const plain = (par.plain || '').trim();
  if (!plain) return false;
  if (/[.!?:;]$/.test(plain)) return false;
  const words = plain.split(/\s+/).filter(Boolean);
  const isAllBold = /^\\textbf\{[\s\S]+\}$/.test((par.latex || '').trim());
  if (isAllBold && words.length <= 9 && plain.length <= 65) return true;
  if (words.length >= 1 && words.length <= 7 && plain.length <= 48) return true;
  return false;
}

function splitFirstWordLatex(latexStr) {
  // ניקוי תווי כיוון נסתרים ורווחים מובילים והסרת \textbf מהמילה הראשונה
  let s = (latexStr || '').replace(/^[\s\u200E\u200F\u202A-\u202E\u2066-\u2069]+/, '').trim();
  const boldStart = s.match(/^\\textbf\{([^\s{}]+)(\s+[\s\S]*?)?\}([\s\S]*)$/);
  if (boldStart) {
    const firstWord = boldStart[1];
    const restInBold = (boldStart[2] || '').trim();
    const afterBold = (boldStart[3] || '').trim();
    const rest = [restInBold ? `\\textbf{${restInBold}}` : '', afterBold].filter(Boolean).join(' ');
    return { opener: firstWord, rest };
  }
  const m = s.match(/^(\S+)(?:\s+([\s\S]*))?$/);
  if (!m) return { opener: s, rest: '' };
  return { opener: m[1], rest: (m[2] || '').trim() };
}

function formatAnswerParagraph(par, labelPrefix = '') {
  if (isSubheadPar(par)) {
    const clean = par.latex.replace(/\\textbf\{([^}]*)\}/g, '$1');
    return `${labelPrefix}\\torahsubhead{${clean}}`;
  }
  const { opener, rest } = splitFirstWordLatex(par.latex);
  if (!rest) {
    return `${labelPrefix}\\torahshortpar{${opener}}{}`;
  }
  // אם בוטל סגנון "חלון" או שהפסקה קצרה (1-2 שורות) — ללא הזחת "חלון" בשורה השנייה כדי שהשורה האחרונה תתמרכז בדיוק באמצע הטור
  const isTwoCol = Number(config.columns) !== 1;
  const minWindowChars = isTwoCol ? 95 : 170;
  if (config.windowStyle === false || par.plain.length < minWindowChars) {
    return `${labelPrefix}\\torahshortpar{${opener}}{${rest}}`;
  }
  // פסקה רגילה — "חלון" של 2 שורות + שורה אחרונה ממורכזת
  return `${labelPrefix}\\torahpar{${opener}}{${rest}}`;
}

// --- סדר הלכות קנוני בשולחן ערוך (חושן משפט, אבן העזר, יורה דעה, אורח חיים) ---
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

// מיפוי וריאציות שמות הלכות לשם התקני המדויק ולמספר הסימן המרכזי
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
  { canonical: 'הלכות מקח וממכר', part: 'חושן משפט', siman: 189, rank: 8 },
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
  // בדיקת התאמה מדויקת או חלקית לרשימת ההלכות התקנית של החלק
  const list = CANONICAL_HALACHA_ORDER[partName] || [];
  const exactIdx = list.indexOf(cleanHal);
  if (exactIdx !== -1) return exactIdx + 1;

  for (const alias of HALACHA_ALIASES) {
    if (alias.part === partName && (cleanHal === alias.canonical || cleanHal.includes(alias.canonical.replace(/^הלכות\s+/, '')))) {
      return alias.rank;
    }
  }

  // fallback: לפי מספר הסימן המינימלי בשולחן ערוך אם קיים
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

// --- סיווג אופליין לפי מילות מפתח הלכתיות (התאמת מילים שלמות!) ---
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

  // אם הופעל מצב חלק ראשי מועדף (כגון חושן משפט) — נעדיף אותו כל עוד יש בו התאמה כלשהי
  const best = (strictPrimary && bestPrimary.score > 0) ? bestPrimary : bestAny;

  return {
    part: best.part,
    halacha: best.halacha,
    saSiman: best.saSiman,
    tocTitle: parsedDoc.extractedTitle || parsedDoc.questionPlain.slice(0, 55),
    indexTerms: [{ term: best.halacha.replace(/^הלכות\s+/, ''), sub: parsedDoc.extractedTitle }],
  };
}

// --- סיווג חכם + יצירת מפתח עניינים אוטומטי באמצעות Gemini API ---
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
  "tocTitle": "כותרת קצרה, ברורה ותמציתית לתוכן העניינים (עד 9 מילים, ללא נקודה בסוף)",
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
  "tocTitle": "כותרת קצרה, ברורה ותמציתית לתוכן העניינים (עד 9 מילים, ללא נקודה בסוף)",
  "indexTerms": [
    { "term": "ערך ראשי למפתח העניינים (מושג הלכתי)", "sub": "תת-ערך קצר (אופציונלי, או null)" }
  ]
}
תן 2 עד 3 ערכים איכותיים ל-indexTerms.`;
  }

  prompt += `

שאלה:
${parsedDoc.questionPlain}

תשובה (תחילה וסיכום):
${parsedDoc.answerPlain.slice(0, 2200)}`;

  try {
    const parsed = await callGeminiGenerateContent(prompt, 0.1);
    if (!parsed.part || !parsed.halacha) throw new Error('JSON חסר שדות');
    return {
      part: parsed.part,
      halacha: parsed.halacha,
      saSiman: Number(parsed.saSiman) || 999,
      tocTitle: parsed.tocTitle || parsedDoc.extractedTitle,
      indexTerms: Array.isArray(parsed.indexTerms) ? parsed.indexTerms : [],
    };
  } catch (err) {
    console.warn(`  [!] שגיאת AI (${err.message}) — עובר לסיווג אופליין.`);
    return null;
  }
}


// --- הגהה ותיקון שגיאות כתיב באמצעות Gemini תוך שמירה מלאה על ארמית וציטוטים ---
async function proofreadWithGemini(parsedDoc) {
  const apiKey = process.env.GEMINI_API_KEY || config.geminiApiKey;
  if (!apiKey || !config.autoProofread) return parsedDoc;

  const payload = {
    questionLatex: parsedDoc.questionLatex,
    answerPars: parsedDoc.answerPars.map((p, idx) => ({ idx, latex: p.latex })),
  };

  const prompt = `אתה מגיה תורני מומחה לספרי שאלות ותשובות בהלכה (שולחן ערוך, גמרא, ראשונים ואחרונים).
תפקידך: לתקן שגיאות כתיב והקלדה (כגון אותיות חסרות/מיותרות/מוחלפות, רווחים כפולים) בטקסט העברי בלבד.

כללי ברזל — חובה לשמור בקפדנות:
1. אל תגע בשום מילה או ביטוי בארמית (כגון: איתא, דאמר, איכא, ליכא, מיתגרי, תרעומת, גוד או אגוד, למימר, דהוי, קמ"ל, תיובתא, הלכתא וכו') — השאר אותן בדיוק כפי שנכתבו!
2. אל תגע בציטוטים מדויקים מהגמרא, מהשולחן ערוך, מהרמב"ם או מהפוסקים, ואל תשנה כתיב מסורתי/תורני מקובל (כגון: קנין/קניין, ממונו, דינא, בי"ד, ע"כ, כו').
3. אל תשנה ניסוח, סגנון, סדר מילים או משמעות הלכתית — תקן רק שגיאות הקלדה ברורות בעברית.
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

    const nextQuestionLatex = (typeof fixed.questionLatex === 'string' && fixed.questionLatex.trim())
      ? fixed.questionLatex.trim()
      : parsedDoc.questionLatex;

    const fixedMap = new Map();
    if (Array.isArray(fixed.answerPars)) {
      for (const item of fixed.answerPars) {
        if (item && typeof item.idx === 'number' && typeof item.latex === 'string' && item.latex.trim()) {
          fixedMap.set(item.idx, item.latex.trim());
        }
      }
    }

    const nextAnswerPars = parsedDoc.answerPars.map((orig, idx) => {
      const updatedLatex = fixedMap.get(idx);
      if (!updatedLatex) return orig;
      return {
        ...orig,
        latex: updatedLatex,
      };
    });

    return {
      ...parsedDoc,
      questionLatex: nextQuestionLatex,
      answerPars: nextAnswerPars,
    };
  } catch (err) {
    console.warn(`  [!] שגיאת הגהה (${err.message}) — ממשיך עם הטקסט המקורי.`);
    return parsedDoc;
  }
}


function normalizeGeminiModel(rawModel) {
  const m = (rawModel || '').trim().replace(/^models\//i, '');
  if (!m) return 'gemini-2.5-flash';
  return m;
}

async function callGeminiGenerateContent(prompt, temperature = 0.1) {
  const apiKey = process.env.GEMINI_API_KEY || config.geminiApiKey;
  if (!apiKey) return null;

  const primaryModel = normalizeGeminiModel(config.geminiModel);
  const candidates = primaryModel === 'gemini-2.5-flash'
    ? ['gemini-2.5-flash']
    : [primaryModel, 'gemini-2.5-flash'];

  let lastErr = null;
  for (const model of candidates) {
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`;
    try {
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          contents: [{ parts: [{ text: prompt }] }],
          generationConfig: { responseMimeType: 'application/json', temperature },
        }),
      });
      if (!res.ok) {
        const errText = await res.text().catch(() => '');
        const shortMsg = errText ? `${res.status} (${model})` : `HTTP ${res.status} (${model})`;
        lastErr = new Error(shortMsg);
        if (res.status === 404 && model !== 'gemini-2.5-flash') continue;
        throw lastErr;
      }
      const data = await res.json();
      const txt = data?.candidates?.[0]?.content?.parts?.[0]?.text;
      if (!txt) throw new Error(`תשובה ריקה ממודל ${model}`);
      return JSON.parse(txt);
    } catch (err) {
      lastErr = err;
    }
  }
  throw lastErr || new Error('שגיאה בפנייה ל-Gemini');
}

// --- יצירת קידומת ה-LaTeX (Preamble) עם LuaLaTeX + multicol + חלון + גימטריה ---
function buildLatexPreamble(bookTitle) {
  const fontCmd = buildFontSpecCommand();
  const baseSize = parseFloat(config.fontSize || '12') || 12;
  const spacingFactor = parseFloat(config.lineSpacingFactor) || 1.36;
  const lineSkip = (baseSize * spacingFactor).toFixed(2);
  const colSep = parseFloat(config.columnSepCm) || 0.65;

  const PAGE_SIZES = {
    b5_jis: { w: '18.2cm', h: '25.7cm', inner: '2.6cm', outer: '2.4cm', top: '2.6cm', bottom: '2.4cm' },
    torah_17x24: { w: '17cm', h: '24cm', inner: '2.2cm', outer: '1.6cm', top: '2.1cm', bottom: '2.0cm' },
    a5: { w: '14.8cm', h: '21cm', inner: '1.9cm', outer: '1.5cm', top: '1.9cm', bottom: '1.8cm' },
  };
  const pg = PAGE_SIZES[config.pageSize] || PAGE_SIZES.b5_jis;

  return String.raw`\documentclass[10pt,twoside]{article}

\usepackage[
  paperwidth=${pg.w},
  paperheight=${pg.h},
  inner=${pg.inner},
  outer=${pg.outer},
  top=${pg.top},
  bottom=${pg.bottom},
  headheight=16pt,
  headsep=14pt
]{geometry}

\usepackage[bidi=basic, layout=lists.tabular]{babel}
\babelprovide[import, main]{hebrew}
${fontCmd}

\usepackage{multicol}
\usepackage{fancyhdr}
\usepackage{graphicx}
\usepackage{amssymb}
\usepackage{xcolor}
\usepackage{needspace}
\usepackage{etoolbox}
\usepackage{hyperref}

\hypersetup{
  colorlinks=false,
  pdfborder={0 0 0},
  pdftitle={${escapeLatex(bookTitle)}}
}

% --- מנוע גימטריה עברית ב-Lua (ט"ו, ט"ז, וצירופים חריגים) ---
\directlua{
  function hebrew_gematria(num, gershayim)
    num = tonumber(num) or 0
    if num <= 0 then return tostring(num) end
    local n = math.floor(num)
    local chars = {}
    local hundreds = {{400,"ת"},{300,"ש"},{200,"ר"},{100,"ק"}}
    local tens = {{90,"צ"},{80,"פ"},{70,"ע"},{60,"ס"},{50,"נ"},{40,"מ"},{30,"ל"},{20,"כ"},{10,"י"}}
    local ones = {{9,"ט"},{8,"ח"},{7,"ז"},{6,"ו"},{5,"ה"},{4,"ד"},{3,"ג"},{2,"ב"},{1,"א"}}

    for _, p in ipairs(hundreds) do
      while n >= p[1] do
        table.insert(chars, p[2])
        n = n - p[1]
      end
    end
    if n == 15 then
      table.insert(chars, "ט"); table.insert(chars, "ו"); n = 0
    elseif n == 16 then
      table.insert(chars, "ט"); table.insert(chars, "ז"); n = 0
    else
      for _, p in ipairs(tens) do
        if n >= p[1] then table.insert(chars, p[2]); n = n - p[1]; break end
      end
      for _, p in ipairs(ones) do
        if n >= p[1] then table.insert(chars, p[2]); n = n - p[1]; break end
      end
    end

    local raw = table.concat(chars)
    local fixes = {
      ["רע"] = {"ע","ר"},
      ["רעה"] = {"ע","ר","ה"},
      ["רצח"] = {"ר","ח","צ"},
      ["שמד"] = {"ש","ד","מ"}
    }
    if fixes[raw] then
      chars = fixes[raw]
    end

    if not gershayim then
      return table.concat(chars)
    end
    local cnt = 0
    for _ in ipairs(chars) do cnt = cnt + 1 end
    if cnt == 0 then
      return ""
    elseif cnt == 1 then
      return chars[1] .. "'"
    else
      local last = table.remove(chars)
      return table.concat(chars) .. '"' .. last
    end
  end
}

\newcommand{\hebgem}[1]{\directlua{tex.sprint(hebrew_gematria(\the\numexpr#1\relax, false))}}
\newcommand{\hebgemg}[1]{\directlua{tex.sprint(hebrew_gematria(\the\numexpr#1\relax, true))}}

% מספור עמודים והערות שוליים בגימטריה
\renewcommand{\thepage}{\hebgem{\value{page}}}
\renewcommand{\thefootnote}{${config.footnoteGershayim ? '\\hebgemg{\\value{footnote}}' : '\\hebgem{\\value{footnote}}'}}

% וידוא סדר טורים מימין לשמאל ב-multicol
\makeatletter
% babel handles RTL columns
\makeatother

\setlength{\columnsep}{${colSep}cm}
\setlength{\multicolsep}{6pt plus 2pt minus 2pt}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0pt plus 1.5pt}
\AtBeginDocument{\frenchspacing}
\clubpenalty=10000
\widowpenalty=300
\displaywidowpenalty=300
\emergencystretch=1.8em
\tolerance=1600
\raggedcolumns

% גודל גופן בסיסי
\newcommand{\settorahfont}{\fontsize{${baseSize}pt}{${lineSkip}pt}\selectfont}

% הקטנת סוגריים (מראי מקומות)
\newcommand{\tparen}[1]{{\fontsize{${(baseSize * 0.85).toFixed(2)}pt}{${(baseSize * 1.15).toFixed(2)}pt}\selectfont #1}}

% עיצוב הערות שוליים בתחתית העמוד
\renewcommand{\footnoterule}{\kern-3pt \hrule width ${((parseFloat(config.footnoteRuleWidthPct) || 35) / 100).toFixed(2)}\textwidth height 0.45pt \kern 4pt}
\makeatletter
\renewcommand{\@makefntext}[1]{%
  \parindent 0pt%
  \noindent\fontsize{${(parseFloat(config.footnoteFontSizePt) || 8.5).toFixed(2)}pt}{${((parseFloat(config.footnoteFontSizePt) || 8.5) * 1.28).toFixed(2)}pt}\selectfont
  \textbf{\@thefnmark.}\ #1\par
}
\makeatother

% כותרות רצות מתהפכות (ימין/שמאל) — עיצוב ספר תורני מוקפד
\newcommand{\bookTitleText}{${escapeLatex(bookTitle)}}
\newcommand{\currentHalacha}{}
\newcommand{\headsepdot}{\hspace{0.45em}\raisebox{0.12ex}{\scriptsize$\blacklozenge$}\hspace{0.45em}}
\newcommand{\headornament}{%
  \hspace{0.55em}%
  \raisebox{0.15ex}{\scriptsize$\blacklozenge$}%
  \hspace{0.55em}%
}
\newcommand{\headrulefill}{\hspace{0.75em}\leaders\hrule height 0.95pt\hfill\hspace{0.75em}}

\newcommand{\bookPageNoteText}{${config.showPageNote ? escapeLatex((config.pageNote || '').trim()) : ''}}
\newcommand{\bookCopyrightText}{${config.showCopyrightFooter ? escapeLatex((config.copyrightText || 'כל הזכויות שמורות ל: המחשב שלי 7416347@gmail.com').trim()) : ''}}

\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\renewcommand{\footrulewidth}{0pt}
\fancyfoot[C]{%
  \ifx\bookPageNoteText\empty\else
    {\fontsize{8.5pt}{11pt}\selectfont\color{black!75}\bookPageNoteText}%
    \ifx\bookCopyrightText\empty\else\quad\cdot\quad\fi
  \fi
  \ifx\bookCopyrightText\empty\else
    {\fontsize{8.5pt}{11pt}\selectfont\color{black!65}\bookCopyrightText}%
  \fi
}
\fancyhead[RO]{%
  \makebox[\textwidth][s]{%
    \fontsize{11.5pt}{14pt}\selectfont
    \textbf{\bookTitleText}%
    \ifx\currentHalacha\empty\else\headornament{\fontsize{10.5pt}{13pt}\selectfont\currentHalacha}\fi
    \headrulefill
    \textbf{\thepage}%
  }%
}
\fancyhead[LE]{%
  \makebox[\textwidth][s]{%
    \fontsize{11.5pt}{14pt}\selectfont
    \textbf{\thepage}%
    \headrulefill
    \ifx\currentHalacha\empty\else{\fontsize{10.5pt}{13pt}\selectfont\currentHalacha}\headornament\fi
    \textbf{\bookTitleText}%
  }%
}

% עיטור סיום סימן
\newcommand{\torahornament}{%
  \par\nopagebreak\vspace{0.55em}%
  \begin{center}%
    \raisebox{2.2pt}{\color{black!65}\rule{1.2cm}{0.45pt}}%
    \hspace{5pt}%
    \raisebox{1.2pt}{\rotatebox{45}{\color{black!75}\rule{2.6pt}{2.6pt}}}%
    \hspace{5pt}%
    \raisebox{0.2pt}{\rotatebox{45}{\rule{4.6pt}{4.6pt}}}%
    \hspace{5pt}%
    \raisebox{1.2pt}{\rotatebox{45}{\color{black!75}\rule{2.6pt}{2.6pt}}}%
    \hspace{5pt}%
    \raisebox{2.2pt}{\color{black!65}\rule{1.2cm}{0.45pt}}%
  \end{center}%
  \vspace{0.7em}%
}

% --- פסקאות "תג": חלון (2 שורות) + שורה אחרונה ממורכזת ---
\newsavebox{\chalonbox}
\newcommand{\torahpar}[2]{%
  \par\addvspace{0.48em plus 3pt minus 1pt}%
  \begingroup
    \settorahfont
    \clubpenalty=10000
    \sbox{\chalonbox}{\textbf{\fontsize{${(baseSize * 1.16).toFixed(2)}pt}{${lineSkip}pt}\selectfont #1}\hspace{0.48em}}%
    \hangindent=\wd\chalonbox
    \hangafter=-2
    \leftskip=0pt plus 0.5fil
    \rightskip=0pt plus -0.5fil
    \parfillskip=0pt plus 1fil
    \noindent\hspace*{-\wd\chalonbox}\usebox{\chalonbox}#2\par
  \endgroup
}

% פסקה קצרה (1-2 שורות) — פתיחה מודגשת ללא הזחת חלון בשורה השנייה, עם מרכוז שורה אחרונה לרוחב כל הטור
\newcommand{\torahshortpar}[2]{%
  \par\addvspace{0.48em plus 2pt minus 1pt}%
  \begingroup
    \settorahfont
    \leftskip=0pt plus 0.5fil
    \rightskip=0pt plus -0.5fil
    \parfillskip=0pt plus 1fil
    \noindent\textbf{\fontsize{${(baseSize * 1.16).toFixed(2)}pt}{${lineSkip}pt}\selectfont #1}\hspace{0.48em}#2\par
  \endgroup
}

% כותרת משנה ממורכזת בתוך הטור (גודל אחיד ומודגש)
\newcommand{\torahsubhead}[1]{%
  \par\addvspace{0.85em plus 3pt minus 1pt}%
  {\centering\textbf{\fontsize{${(baseSize * 1.08).toFixed(2)}pt}{${lineSkip}pt}\selectfont #1}\par}%
  \nopagebreak\vspace{0.25em}%
}

% חלק בספר (שער משנה)
\newcommand{\torahpart}[1]{%
  \clearpage
  \gdef\currentHalacha{}%
  \vspace*{0.8cm}%
  \begin{center}%
    \textbf{\fontsize{19pt}{24pt}\selectfont #1}%
  \end{center}%
  \vspace{0.5cm}%
}

% כותרת הלכות (גופן מוגדל ורווח מדויק ללא פער מיותר)
\newcommand{\torahhalacha}[1]{%
  \par\needspace{9\baselineskip}%
  \gdef\currentHalacha{#1}%
  \vspace{0.5em}%
  {\centering\textbf{\fontsize{17.5pt}{21pt}\selectfont #1}\par}%
  \nopagebreak\vspace{0.35em}%
}

% כותרת סימן + שאלה + תשובה
\newcounter{siman}
\newcommand{\simanheader}[3]{%
  \par\refstepcounter{siman}%
  \label{#1}%
  \needspace{8\baselineskip}%
  \vspace{0.25em}%
  {\centering
    \textbf{\fontsize{13.5pt}{17pt}\selectfont \hebgemg{\value{siman}}}\par
    \if\relax\detokenize{#2}\relax\else
      \vspace{0.65em}%
      \textbf{\fontsize{12.5pt}{16pt}\selectfont שאלה:}\par
      \vspace{0.65em}%
      \begin{minipage}{0.82\textwidth}%
        \fontsize{12pt}{16.8pt}\selectfont\bfseries
        \leftskip=0pt plus 0.5fil
        \rightskip=0pt plus -0.5fil
        \parfillskip=0pt plus 1fil
        #2\par
      \end{minipage}\par
      \vspace{1.2em}%
    \fi
    \textbf{\fontsize{11.5pt}{15pt}\selectfont תשובה:}\par}%
  \nopagebreak\vspace{0.65em}%
}

% שורות תוכן עניינים
\newcommand{\tocpart}[1]{%
  \par\vspace{0.65em}%
  \begin{center}\textbf{\fontsize{13.5pt}{17pt}\selectfont #1}\end{center}%
  \vspace{0.15em}%
}
\newcommand{\tochalacha}[2]{%
  \par\vspace{0.45em}\nopagebreak
  \noindent\textbf{\fontsize{11.5pt}{15pt}\selectfont #1}\hspace{0.4em}\dotfill\hspace{0.4em}\textbf{\pageref{#2}}\par
}
\newcommand{\tocsiman}[3]{%
  \par\vspace{0.15em}%
  \noindent\hspace*{1em}\textbf{#1.}\ #2\hspace{0.4em}\dotfill\hspace{0.4em}\pageref{#3}\par
}

\begin{document}
\settorahfont
`;
}

// --- הפונקציה הראשית ---
const PART_ORDER = [
  'חושן משפט', 'אבן העזר', 'יורה דעה', 'אורח חיים',
  'סדר זרעים', 'סדר מועד', 'סדר נשים', 'סדר נזיקין', 'סדר קדשים', 'סדר טהרות',
  'חידושי תורה'
];

async function main() {
  if (!fs.existsSync(INPUT_DIR)) {
    fs.mkdirSync(INPUT_DIR, { recursive: true });
  }

  const files = fs.readdirSync(INPUT_DIR)
    .filter(f => f.toLowerCase().endsWith('.docx') && !f.startsWith('~$'))
    .sort((a, b) => a.localeCompare(b, 'he', { numeric: true }));

  if (files.length === 0) {
    console.log('תיקיית input_docx ריקה. הכנס אליה קבצי Word (.docx) והרץ שוב: node build.js');
    return;
  }

  console.log(`נמצאו ${files.length} קבצי Word בתיקייה input_docx...`);

  let plan = {};
  if (fs.existsSync(PLAN_PATH) && !RECLASSIFY) {
    plan = JSON.parse(fs.readFileSync(PLAN_PATH, 'utf8'));
  }

  const items = [];
  const hasAi = Boolean(process.env.GEMINI_API_KEY || config.geminiApiKey);
  console.log(hasAi ? 'מצב סיווג: בינה מלאכותית (Gemini) + מטמון book-plan.json' : 'מצב סיווג: אופליין לפי מילות מפתח (להפעלת AI הוסף geminiApiKey ב-config.json)');

  const PROOF_CACHE_PATH = path.join(ROOT, 'proofread-cache.json');
  const REPROOFREAD = process.argv.includes('--reproofread');
  let proofCache = {};
  if (fs.existsSync(PROOF_CACHE_PATH) && !REPROOFREAD) {
    try { proofCache = JSON.parse(fs.readFileSync(PROOF_CACHE_PATH, 'utf8')); } catch (_) {}
  }

  for (const file of files) {
    const fullPath = path.join(INPUT_DIR, file);
    const stat = fs.statSync(fullPath);
    const fileSig = `${stat.size}_${Math.floor(stat.mtimeMs)}`;
    const paragraphs = parseDocx(fullPath);
    let parsedDoc = splitQuestionAnswer(paragraphs, file);

    if (hasAi && config.autoProofread) {
      if (proofCache[file] && proofCache[file].sig === fileSig) {
        parsedDoc = {
          ...parsedDoc,
          questionLatex: proofCache[file].questionLatex,
          answerPars: proofCache[file].answerPars,
        };
      } else {
        process.stdout.write(`  מגיה (AI): ${file} ... `);
        parsedDoc = await proofreadWithGemini(parsedDoc);
        proofCache[file] = {
          sig: fileSig,
          questionLatex: parsedDoc.questionLatex,
          answerPars: parsedDoc.answerPars,
        };
        console.log('הושלם');
      }
    }

    if (!plan[file]) {
      process.stdout.write(`  מסווג: ${file} ... `);
      const aiRes = hasAi ? await classifyWithGemini(parsedDoc) : null;
      plan[file] = aiRes || classifyOffline(parsedDoc);
      console.log(`-> ${plan[file].part} | ${plan[file].halacha} (${config.bookPreset === 'chidushim_shas' ? 'דף' : 'סי\''} ${plan[file].saSiman})`);
    }

    plan[file] = normalizeClassificationMeta(plan[file]);
    items.push({ file, meta: plan[file], doc: parsedDoc });
  }

  fs.writeFileSync(PROOF_CACHE_PATH, JSON.stringify(proofCache, null, 2), 'utf8');

  fs.writeFileSync(PLAN_PATH, JSON.stringify(plan, null, 2), 'utf8');

  // קיבוץ לפי חלק -> הלכות ומיון לפי סדר השו"ע
  const byPart = new Map();
  for (const item of items) {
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

  // בניית מבנה מסודר + תגיות TOC + שני מפתחות (1. לפי אותיות א'-ב', 2. לפי הלכות)
  const structured = [];
  const indexMap = new Map(); // מפתח 1: לפי אותיות א'-ב' (מושגים הלכתיים)
  const halIndexList = []; // מפתח 2: לפי הלכות (לפי סדר השו"ע)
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
      const halEntries = [];

      for (const item of hItems) {
        simanNum++;
        const sLabel = `sim:${simanNum}`;
        const simanGem = toHebrew(simanNum, true);
        simanList.push({ ...item, simanNum, simanGem, sLabel });

        // הזנה למפתח 1 (לפי אותיות א'-ב') — מפנה לאות הסימן הרץ (א', ב', ק"נ...)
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

        // הזנה למפתח 2 (לפי הלכות) — כל שאלה מופיעה עם אות הסימן הרצה שלה בספר
        const cleanTitle = (item.meta.tocTitle || item.doc.extractedTitle || '').trim();
        halEntries.push({ simanNum, simanGem, sLabel, text: cleanTitle });
      }

      halList.push({ hName, hLabel, simanList });
      if (halEntries.length > 0) {
        halIndexList.push({ partName: pName, hName: (hName || 'עניינים שונים').trim(), entries: halEntries });
      }
    }
    structured.push({ pName, halList });
  }

  // --- כתיבת קובץ book.tex ---
  const tex = [];
  tex.push(buildLatexPreamble(config.bookTitle));

  // 1. עמוד שער
  tex.push(String.raw`
\thispagestyle{empty}
\begin{center}
  \vspace*{2.5cm}
  {\fontsize{15pt}{20pt}\selectfont שאלות ותשובות}\\[0.5cm]
  {\fontsize{36pt}{42pt}\selectfont\textbf{${escapeLatex(config.bookTitle)}}}\\[0.5cm]
  {\fontsize{15pt}{20pt}\selectfont ${escapeLatex(config.subtitle || '')}}\\[1.5cm]
  \torahornament
  \vspace{1.2cm}
  {\fontsize{13pt}{18pt}\selectfont בעזר החונן לאדם דעת}\\[0.35cm]
  {\fontsize{16pt}{20pt}\selectfont\textbf{${escapeLatex(config.author || '')}}}
\end{center}
\clearpage
`);

  // 2. תוכן העניינים
  tex.push(String.raw`
\gdef\currentHalacha{תוכן העניינים}
\begin{center}
  \textbf{\fontsize{18pt}{22pt}\selectfont תוכן העניינים}
\end{center}
\vspace{0.5em}
`);

  for (const partObj of structured) {
    tex.push(`\\tocpart{${escapeLatex(partObj.pName)}}`);
    for (const halObj of partObj.halList) {
      tex.push(`\\tochalacha{${escapeLatex(halObj.hName)}}{${halObj.hLabel}}`);
      for (const s of halObj.simanList) {
        tex.push(`\\tocsiman{${toHebrew(s.simanNum)}}{${escapeLatex(s.meta.tocTitle)}}{${s.sLabel}}`);
      }
    }
  }
  tex.push('\\clearpage\n');

  // 3. גוף הספר (חלקים -> הלכות -> סימנים)
  for (const partObj of structured) {
    tex.push(`\\torahpart{${escapeLatex(partObj.pName)}}`);
    for (const halObj of partObj.halList) {
      tex.push(`\\torahhalacha{${escapeLatex(halObj.hName)}}\\label{${halObj.hLabel}}`);
      for (const s of halObj.simanList) {
        const numCols = Number(config.columns) === 1 ? 1 : 2;
        if (config.footnoteNumbering === 'per_siman') {
          tex.push('\\setcounter{footnote}{0}');
        }
        tex.push(`\\simanheader{${s.sLabel}}{${s.doc.questionLatex}}{}`);
        if (numCols === 2) tex.push('\\begin{multicols}{2}');
        for (const p of s.doc.answerPars) {
          tex.push(formatAnswerParagraph(p));
        }
        if (numCols === 2) tex.push('\\end{multicols}');
        tex.push('\\torahornament\n');
      }
    }
  }

  // 4א. מפתח העניינים — לפי אותיות א'-ב'
  if (indexMap.size > 0) {
    tex.push(String.raw`
\clearpage
\gdef\currentHalacha{מפתח העניינים\headsepdot לפי אותיות}
\begin{center}
  \textbf{\fontsize{19pt}{23pt}\selectfont מפתח העניינים}\\[0.2em]
  {\fontsize{11.5pt}{14.5pt}\selectfont לפי סדר האלף-בית}
\end{center}
\vspace{0.55em}
\begin{multicols}{2}
\fontsize{9.5pt}{13.2pt}\selectfont
`);
    const sortedTerms = [...indexMap.keys()].sort((a, b) => normalizeHebrew(a).localeCompare(normalizeHebrew(b), 'he'));
    let lastLetter = '';

    for (const term of sortedTerms) {
      const firstCh = normalizeHebrew(term).charAt(0);
      if (firstCh && firstCh !== lastLetter) {
        if (lastLetter) tex.push('\\vspace{0.7em}');
        lastLetter = firstCh;
        tex.push(`\\par\\noindent\\nopagebreak{\\centering\\textbf{\\fontsize{13pt}{16pt}\\selectfont ${escapeLatex(firstCh)}}\\par}\\nopagebreak\\vspace{0.3em}`);
      }
      const entry = indexMap.get(term);
      const mainRefs = entry.simans
        .sort((a, b) => a.simanNum - b.simanNum)
        .map(x => `סי' ${escapeLatex(toHebrew(x.simanNum, false))} (עמ' \\pageref{${x.sLabel}})`)
        .join(', ');

      tex.push(`\\par\\noindent\\textbf{${escapeLatex(term)}}${mainRefs ? `\\hspace{0.35em}\\dotfill\\hspace{0.35em}${mainRefs}` : ''}\\par\\vspace{0.15em}`);

      const sortedSubs = [...entry.subs.keys()].sort((a, b) => normalizeHebrew(a).localeCompare(normalizeHebrew(b), 'he'));
      for (const sub of sortedSubs) {
        const subRefs = entry.subs.get(sub)
          .sort((a, b) => a.simanNum - b.simanNum)
          .map(x => `\\textbf{${escapeLatex(toHebrew(x.simanNum, false))}} (עמ' \\pageref{${x.sLabel}})`)
          .join(', ');
        tex.push(`\\par\\noindent\\hspace*{0.7em}${escapeLatex(sub)}\\hspace{0.35em}\\dotfill\\hspace{0.35em}${subRefs}\\par\\vspace{0.12em}`);
      }
    }
    tex.push('\\end{multicols}\n');
  }


  tex.push('\\end{document}\n');

  fs.writeFileSync(OUT_TEX, tex.join('\n'), 'utf8');
  console.log(`\nנוצר book.tex (${items.length} סימנים). מהדר עם LuaLaTeX (2 הרצות לסנכרון מספרי עמודים)...`);

  const t0 = Date.now();
  const luaArgs = ['-interaction=nonstopmode', '-halt-on-error', 'book.tex'];
  execFileSync('lualatex', luaArgs, { cwd: ROOT, stdio: 'inherit' });
  execFileSync('lualatex', luaArgs, { cwd: ROOT, stdio: 'inherit' });

  // ניקוי קבצי עזר זמניים
  for (const ext of ['.aux', '.log', '.out']) {
    const p = path.join(ROOT, 'book' + ext);
    if (fs.existsSync(p)) {
      try { fs.unlinkSync(p); } catch (_) {}
    }
  }

  const sec = ((Date.now() - t0) / 1000).toFixed(2);
  console.log(`\nהספר מוכן: ${OUT_PDF} (הודר ב-${sec} שניות)!`);
}

main().catch(err => {
  console.error('\nשגיאה:', err.message || err);
  process.exit(1);
});
