if (process.argv.includes('--run-build')) {
  require('./build.js');
  return;
}

const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn, exec, execFileSync } = require('child_process');

const PORT = 4173;
const ROOT = process.pkg ? path.dirname(process.execPath) : __dirname;
const ASSET_DIR = __dirname;
const INPUT_DIR = path.join(ROOT, 'input_docx');
const CONFIG_PATH = path.join(ROOT, 'config.json');
const PLAN_PATH = path.join(ROOT, 'book-plan.json');
const PROFILES_PATH = path.join(ROOT, 'style-profiles.json');
const QA_REPORT_PATH = path.join(ROOT, 'qa-report.json');
const BUILD_SCRIPT = path.join(ASSET_DIR, 'build.js');
const PDF_PATH = path.join(ROOT, 'book.pdf');
const HTML_PATH = path.join(ASSET_DIR, 'index.html');
const FONTS_DIR = path.join(ROOT, 'fonts');
const DIST_DIR = path.join(ROOT, 'dist');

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
  pageBorderStyle: 'none',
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
  titlePageStyle: 'classic',
  titleTopLabel: 'שאלות ותשובות',
  titleAuthorPrefix: 'בעזר החונן לאדם דעת',
  titleFontSizePt: 36,
  blankPageAfterTitle: true,
  headerStyle: 'classic_rule',
  pageNumberPosition: 'header',
  pageNumberStyle: 'hebrew',
  simanHeaderStyle: 'classic',
  questionBoxStyle: 'classic',
  questionLabel: 'שאלה:',
  answerLabel: 'תשובה:',
  keepQuestionWithAnswer: true,
  ornamentStyle: 'diamonds',
  partFontSizePt: 19,
  halachaFontSizePt: 17.5,
  subheadStyle: 'centered_bold',
  edgeTabs: false,
  edgeTabShade: 62,
  sectionNotesMode: 'margin',
  sectionNoteFontSizePt: 7.5,
  sectionNoteLength: 'short',
  headingAuthorStyle: 'halachic',
  inlineTagStyle: 'bar',
  preventWidows: true,
  stripEditorialNotes: true,
  columnSepCm: 0.65,
  columnRuleWidthPt: 0,
  footnoteNumbering: 'running',
  footnoteGershayim: false,
  footnoteFontSizePt: 8.5,
  footnoteRuleWidthPct: 35,
  footnoteRuleAlign: 'right',
  footnoteMarkStyle: 'superscript',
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

const PERSONAL_STYLE_SNAPSHOT = {
  pageSize: 'b5_jis',
  customPageWidthCm: 18.2,
  customPageHeightCm: 25.7,
  customMargins: false,
  marginInnerCm: 2.6,
  marginOuterCm: 2.4,
  marginTopCm: 2.6,
  marginBottomCm: 2.4,
  pageBorderStyle: 'none',
  columns: 2,
  columnSepCm: 0.65,
  columnRuleWidthPt: 0,
  fontName: 'Livorna',
  headingFontName: '',
  fontSize: '12pt',
  lineSpacingFactor: 1.36,
  paragraphGapEm: 0.48,
  windowStyle: true,
  windowLines: 2,
  openerScale: 1.16,
  openerBold: true,
  centerLastLine: true,
  parenScale: 0.85,
  titlePageStyle: 'classic',
  titleTopLabel: 'שאלות ותשובות',
  titleAuthorPrefix: 'בעזר החונן לאדם דעת',
  titleFontSizePt: 36,
  blankPageAfterTitle: true,
  headerStyle: 'classic_rule',
  pageNumberPosition: 'header',
  pageNumberStyle: 'hebrew',
  simanHeaderStyle: 'classic',
  questionBoxStyle: 'classic',
  questionLabel: 'שאלה:',
  answerLabel: 'תשובה:',
  keepQuestionWithAnswer: true,
  ornamentStyle: 'diamonds',
  partFontSizePt: 19,
  halachaFontSizePt: 17.5,
  subheadStyle: 'centered_bold',
  footnoteNumbering: 'running',
  footnoteGershayim: false,
  footnoteFontSizePt: 8.5,
  footnoteRuleWidthPct: 35,
  footnoteRuleAlign: 'right',
  footnoteMarkStyle: 'superscript',
  sectionNotesMode: 'margin',
  sectionNoteFontSizePt: 7.5,
  sectionNoteLength: 'short',
  inlineTagStyle: 'bar',
  preventWidows: true,
  edgeTabs: false,
  edgeTabShade: 62,
  includeToc: true,
  includeIndex: true,
  tocColumns: 1,
  indexColumns: 2,
  pageNote: '',
  showPageNote: true,
  showCopyrightFooter: false,
};

const BUILTIN_PROFILES = [
  {
    id: 'personal_meat_tzori',
    name: 'העיצוב האישי שלי — מעט צרי (המקורי)',
    description: 'הגדרות העימוד המקוריות והאישיות שלך לספר מעט צרי: B5 (18.2×25.7), 2 טורים, Livorna 12pt, מרווח 1.36, חלון 2 שורות, ציוני שוליים וכותרת קלאסית.',
    locked: true,
    isPersonal: true,
    bookInfo: {
      bookPreset: 'shut_cm',
      bookTitle: 'מעט צרי',
      subtitle: 'עיונים וביאורים וברורי דין בשו"ע חושן משפט',
      author: 'אליהו הכהן כץ',
      primaryPart: 'חושן משפט',
      strictPrimaryPart: true,
    },
    style: { ...PERSONAL_STYLE_SNAPSHOT },
  },
  {
    id: 'builtin_shut_tabs',
    name: 'שו"ת קלאסי + לשוניות צד',
    description: 'פורמט 17×24 ס"מ, 2 טורים, לשוניות ניווט אפורות בשולי הדף, תוויות נושא בתוך הטור, כותרות סימן מעוטרות.',
    locked: true,
    isPersonal: false,
    style: {
      ...PERSONAL_STYLE_SNAPSHOT,
      pageSize: 'torah_17x24',
      columns: 2,
      fontSize: '11.5pt',
      lineSpacingFactor: 1.34,
      sectionNotesMode: 'inline',
      inlineTagStyle: 'bar',
      edgeTabs: true,
      edgeTabShade: 62,
      simanHeaderStyle: 'decorated',
      questionBoxStyle: 'classic',
      titlePageStyle: 'double_frame',
      headerStyle: 'classic_rule',
    },
  },
  {
    id: 'builtin_halacha_ornate',
    name: 'ספר הלכה מהודר (מסגרות)',
    description: 'מסגרת עמוד כפולה, שער מעוטר, קו הפרדה אנכי בין טורים, תיבת שאלה ממוסגרת וכותרות סימן במסגרת.',
    locked: true,
    isPersonal: false,
    style: {
      ...PERSONAL_STYLE_SNAPSHOT,
      pageSize: 'torah_17x24',
      pageBorderStyle: 'double',
      columns: 2,
      columnRuleWidthPt: 0.4,
      columnSepCm: 0.75,
      titlePageStyle: 'ornate_frame',
      headerStyle: 'underline',
      simanHeaderStyle: 'boxed',
      questionBoxStyle: 'framed',
      ornamentStyle: 'flourish',
      subheadStyle: 'underlined',
      sectionNotesMode: 'inline',
      inlineTagStyle: 'pill',
      edgeTabs: false,
    },
  },
  {
    id: 'builtin_shas_spacious',
    name: 'חידושי ש"ס מרווח (טור אחד)',
    description: 'טור אחד רציף ומרווח לקריאה נוחה בחידושי סוגיות, כותרת ממורכזת נקייה, מספור עמוד בתחתית.',
    locked: true,
    isPersonal: false,
    style: {
      ...PERSONAL_STYLE_SNAPSHOT,
      pageSize: 'b5_jis',
      columns: 1,
      fontSize: '12.5pt',
      lineSpacingFactor: 1.44,
      paragraphGapEm: 0.58,
      titlePageStyle: 'double_frame',
      titleTopLabel: 'חידושי תורה',
      headerStyle: 'centered_simple',
      pageNumberPosition: 'footer_center',
      pageNumberStyle: 'hebrew_gershayim',
      simanHeaderStyle: 'prefix_siman',
      questionBoxStyle: 'shaded',
      ornamentStyle: 'line',
      sectionNotesMode: 'inline',
      inlineTagStyle: 'bold',
      edgeTabs: false,
      footnoteMarkStyle: 'parens',
    },
  },
  {
    id: 'builtin_kuntras_a5',
    name: 'קונטרס מודרני נקי (A5)',
    description: 'פורמט A5 קומפקטי, טור אחד, שער וכותרת מינימליסטיים, שאלה עם פס צד, איפוס הערות שוליים לכל סימן.',
    locked: true,
    isPersonal: false,
    style: {
      ...PERSONAL_STYLE_SNAPSHOT,
      pageSize: 'a5',
      columns: 1,
      fontSize: '11pt',
      lineSpacingFactor: 1.38,
      windowStyle: true,
      centerLastLine: false,
      titlePageStyle: 'minimal',
      headerStyle: 'minimal',
      pageNumberPosition: 'footer_outer',
      simanHeaderStyle: 'prefix_siman',
      questionBoxStyle: 'side_bar',
      ornamentStyle: 'stars',
      subheadStyle: 'side_accent',
      footnoteNumbering: 'per_siman',
      footnoteRuleAlign: 'center',
      sectionNotesMode: 'none',
      edgeTabs: false,
    },
  },
];

function loadAllProfiles() {
  const saved = readJsonSafe(PROFILES_PATH, { profiles: [] });
  const savedList = Array.isArray(saved.profiles) ? saved.profiles : [];
  const builtinIds = new Set(BUILTIN_PROFILES.map(p => p.id));
  const customOnly = savedList.filter(p => p && p.id && !builtinIds.has(p.id));
  return [...BUILTIN_PROFILES, ...customOnly];
}

function saveCustomProfiles(allProfiles) {
  const builtinIds = new Set(BUILTIN_PROFILES.map(p => p.id));
  const personal = BUILTIN_PROFILES[0];
  const customOnly = allProfiles.filter(p => p && p.id && !builtinIds.has(p.id));
  fs.writeFileSync(PROFILES_PATH, JSON.stringify({ profiles: [personal, ...customOnly] }, null, 2), 'utf8');
}

function ensureEnv() {
  if (!fs.existsSync(INPUT_DIR)) fs.mkdirSync(INPUT_DIR, { recursive: true });
  if (!fs.existsSync(FONTS_DIR)) fs.mkdirSync(FONTS_DIR, { recursive: true });
  if (!fs.existsSync(CONFIG_PATH)) {
    fs.writeFileSync(CONFIG_PATH, JSON.stringify(DEFAULT_CONFIG, null, 2), 'utf8');
  }
}

function readJsonSafe(filePath, fallback) {
  try {
    if (!fs.existsSync(filePath)) return fallback;
    const raw = fs.readFileSync(filePath, 'utf8').replace(/^\uFEFF/, '');
    return JSON.parse(raw);
  } catch (_) {
    return fallback;
  }
}

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
  });
  res.end(body);
}

function readBodyJson(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on('data', chunk => chunks.push(chunk));
    req.on('end', () => {
      try {
        const text = Buffer.concat(chunks).toString('utf8');
        resolve(text ? JSON.parse(text) : {});
      } catch (err) {
        reject(err);
      }
    });
    req.on('error', reject);
  });
}

function createPortablePackage() {
  if (!fs.existsSync(DIST_DIR)) fs.mkdirSync(DIST_DIR, { recursive: true });
  const stageDir = path.join(DIST_DIR, 'TorahTypeset_Portable');
  if (fs.existsSync(stageDir)) fs.rmSync(stageDir, { recursive: true, force: true });
  fs.mkdirSync(stageDir, { recursive: true });

  // העתקת קבצי הליבה והממשק
  const coreFiles = ['build.js', 'ui-server.js', 'index.html', 'package.json', '1.png'];
  for (const f of coreFiles) {
    const src = path.join(ROOT, f);
    if (fs.existsSync(src)) fs.copyFileSync(src, path.join(stageDir, f));
  }

  // יצירת config.json נקי להפצה (ללא מפתח API אישי כדי לא לשתף מפתח פרטי בטעות)
  const currentCfg = { ...DEFAULT_CONFIG, ...readJsonSafe(CONFIG_PATH, {}) };
  const cleanCfg = { ...currentCfg, geminiApiKey: '' };
  fs.writeFileSync(path.join(stageDir, 'config.json'), JSON.stringify(cleanCfg, null, 2), 'utf8');

  // יצירת קובץ הפעלה קליק כפול
  const batLines = [
    '@echo off',
    'cd /d "%~dp0"',
    'node ui-server.js',
    'if errorlevel 1 pause',
  ].join('\r\n');
  fs.writeFileSync(path.join(stageDir, 'הפעל_תוכנה.bat'), batLines, 'utf8');

  // יצירת תיקיות ריקות מוכנות לקלט וגופנים
  fs.mkdirSync(path.join(stageDir, 'input_docx'), { recursive: true });
  const fontsDest = path.join(stageDir, 'fonts');
  fs.mkdirSync(fontsDest, { recursive: true });
  const readmeText = [
    'ברוכים הבאים למערכת העימוד התורני!',
    '=============================',
    '1. להפעלת התוכנה: לחץ לחיצה כפולה על "הפעל_תוכנה.bat".',
    '2. הוספת גופנים: ניתן להעלות קובצי גופן (.ttf / .otf) ישירות דרך הממשק הגרפי בלשונית הגופנים או להניח בתיקיית fonts.',
    '   שים לב: יש להשתמש בגופנים בעלי רישיון מתאים לשימוש/הפצה.',
    '3. הוספת קבצים: הכנס קבצי Word (.docx) לתיקיית input_docx או העלה אותם דרך הממשק.',
    '4. הגדרות AI (אופציונלי): ניתן להזין מפתח Gemini API אישי בהגדרות להפעלת הגהה וסיווג אוטומטי.',
  ].join('\r\n');
  fs.writeFileSync(path.join(stageDir, 'קרא_אותי_הפצה.txt'), readmeText, 'utf8');

  // העתקת node_modules אם קיים כדי שהמקבל לא יצטרך להתקין מהרשת
  const nmSrc = path.join(ROOT, 'node_modules');
  if (fs.existsSync(nmSrc)) {
    fs.cpSync(nmSrc, path.join(stageDir, 'node_modules'), { recursive: true, verbatimSymlinks: true });
  }

  const stamp = new Date().toISOString().slice(0, 10);
  const zipPath = path.join(DIST_DIR, `TorahTypeset_${stamp}.zip`);
  if (fs.existsSync(zipPath)) fs.unlinkSync(zipPath);

  execFileSync('powershell.exe', [
    '-NoProfile',
    '-Command',
    `Compress-Archive -Path "${stageDir}\\*" -DestinationPath "${zipPath}" -Force`,
  ], { stdio: 'pipe' });

  fs.rmSync(stageDir, { recursive: true, force: true });
  return zipPath;
}

let isBuilding = false;
let lastBuildLog = '';
let lastBuildCode = null;

function appendBuildLog(txt) {
  lastBuildLog += txt;
  if (lastBuildLog.length > 35000) lastBuildLog = lastBuildLog.slice(-35000);
}

const server = http.createServer(async (req, res) => {
  ensureEnv();
  const parsedUrl = new URL(req.url, `http://127.0.0.1:${PORT}`);
  const pathname = parsedUrl.pathname;

  try {
    if (req.method === 'GET' && pathname === '/') {
      const html = fs.readFileSync(HTML_PATH, 'utf8');
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      return res.end(html);
    }

    if (req.method === 'GET' && pathname === '/logo.png') {
      const logoPath = path.join(ASSET_DIR, '1.png');
      if (fs.existsSync(logoPath)) {
        const buf = fs.readFileSync(logoPath);
        res.writeHead(200, { 'Content-Type': 'image/png', 'Content-Length': buf.length });
        return res.end(buf);
      }
      res.writeHead(404);
      return res.end('No logo');
    }

    if (req.method === 'GET' && pathname === '/api/state') {
      const config = { ...DEFAULT_CONFIG, ...readJsonSafe(CONFIG_PATH, {}) };
      const plan = readJsonSafe(PLAN_PATH, {});
      const files = fs.readdirSync(INPUT_DIR)
        .filter(f => f.toLowerCase().endsWith('.docx') && !f.startsWith('~$'))
        .sort((a, b) => a.localeCompare(b, 'he', { numeric: true }))
        .map(name => {
          const st = fs.statSync(path.join(INPUT_DIR, name));
          return {
            name,
            sizeKb: Math.max(1, Math.round(st.size / 1024)),
            meta: plan[name] || null,
          };
        });

      return sendJson(res, 200, {
        config,
        plan,
        files,
        profiles: loadAllProfiles(),
        qaReport: readJsonSafe(QA_REPORT_PATH, null),
        pdfExists: fs.existsSync(PDF_PATH),
        isBuilding,
        lastBuildLog,
        lastBuildCode,
      });
    }

    if (req.method === 'GET' && pathname === '/api/qa') {
      return sendJson(res, 200, { ok: true, qaReport: readJsonSafe(QA_REPORT_PATH, null) });
    }

    if (req.method === 'GET' && pathname === '/api/pdf') {
      if (!fs.existsSync(PDF_PATH)) {
        res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
        return res.end('קובץ PDF טרם נוצר.');
      }
      const stat = fs.statSync(PDF_PATH);
      res.writeHead(200, {
        'Content-Type': 'application/pdf',
        'Content-Length': stat.size,
        'Content-Disposition': 'inline; filename="book.pdf"',
        'Cache-Control': 'no-store',
      });
      return fs.createReadStream(PDF_PATH).pipe(res);
    }

    if (req.method === 'GET' && pathname === '/api/profiles') {
      return sendJson(res, 200, { ok: true, profiles: loadAllProfiles() });
    }

    if (req.method === 'POST' && pathname === '/api/profiles/save') {
      const body = await readBodyJson(req);
      const name = String(body.name || '').trim();
      if (!name) return sendJson(res, 400, { ok: false, error: 'נא להזין שם לפרופיל.' });
      const builtinIds = new Set(BUILTIN_PROFILES.map(p => p.id));
      let id = String(body.id || '').trim();
      if (!id || builtinIds.has(id)) {
        id = 'custom_' + Date.now();
      }
      const all = loadAllProfiles();
      const entry = {
        id,
        name,
        description: String(body.description || 'פרופיל עיצוב אישי שמור').trim(),
        locked: false,
        isPersonal: false,
        style: body.style && typeof body.style === 'object' ? body.style : {},
      };
      const idx = all.findIndex(p => p.id === id);
      if (idx >= 0) all[idx] = entry;
      else all.push(entry);
      saveCustomProfiles(all);
      return sendJson(res, 200, { ok: true, profile: entry, profiles: loadAllProfiles() });
    }

    if (req.method === 'POST' && pathname === '/api/profiles/delete') {
      const body = await readBodyJson(req);
      const id = String(body.id || '').trim();
      const builtinIds = new Set(BUILTIN_PROFILES.map(p => p.id));
      if (!id || builtinIds.has(id)) {
        return sendJson(res, 400, { ok: false, error: 'לא ניתן למחוק פרופיל מערכת או את הפרופיל האישי המוגן.' });
      }
      const next = loadAllProfiles().filter(p => p.id !== id);
      saveCustomProfiles(next);
      return sendJson(res, 200, { ok: true, profiles: loadAllProfiles() });
    }

    if (req.method === 'POST' && pathname === '/api/config') {
      const body = await readBodyJson(req);
      const existing = readJsonSafe(CONFIG_PATH, {});
      const merged = { ...DEFAULT_CONFIG, ...existing, ...body };
      fs.writeFileSync(CONFIG_PATH, JSON.stringify(merged, null, 2), 'utf8');
      return sendJson(res, 200, { ok: true, config: merged });
    }

    if (req.method === 'POST' && pathname === '/api/plan') {
      const body = await readBodyJson(req);
      fs.writeFileSync(PLAN_PATH, JSON.stringify(body, null, 2), 'utf8');
      return sendJson(res, 200, { ok: true });
    }

    if (req.method === 'POST' && pathname === '/api/upload') {
      const body = await readBodyJson(req);
      const list = Array.isArray(body.files) ? body.files : [];
      const added = [];
      for (const item of list) {
        if (!item || !item.name || !item.base64) continue;
        const safeName = path.basename(item.name);
        if (!safeName.toLowerCase().endsWith('.docx') || safeName.startsWith('~$')) continue;
        const buf = Buffer.from(item.base64, 'base64');
        fs.writeFileSync(path.join(INPUT_DIR, safeName), buf);
        added.push(safeName);
      }
      return sendJson(res, 200, { ok: true, added });
    }

    if (req.method === 'POST' && pathname === '/api/delete-all-files') {
      const files = fs.readdirSync(INPUT_DIR)
        .filter(f => f.toLowerCase().endsWith('.docx') && !f.startsWith('~$'));
      let deleted = 0;
      for (const name of files) {
        const target = path.join(INPUT_DIR, name);
        if (fs.existsSync(target)) {
          fs.unlinkSync(target);
          deleted++;
        }
      }
      return sendJson(res, 200, { ok: true, deleted });
    }

    if (req.method === 'POST' && pathname === '/api/delete-file') {
      const body = await readBodyJson(req);
      const safeName = path.basename(body.name || '');
      const target = path.join(INPUT_DIR, safeName);
      if (safeName && fs.existsSync(target)) {
        fs.unlinkSync(target);
      }
      return sendJson(res, 200, { ok: true });
    }

    if (req.method === 'POST' && pathname === '/api/reveal-pdf') {
      if (!fs.existsSync(PDF_PATH)) {
        return sendJson(res, 404, { ok: false, error: 'קובץ הספר המוכן טרם נוצר. לחץ קודם על "בנה ספר".' });
      }
      exec(`explorer /select,"${PDF_PATH}"`);
      return sendJson(res, 200, { ok: true });
    }

    if (req.method === 'POST' && pathname === '/api/open-pdf') {
      if (!fs.existsSync(PDF_PATH)) {
        return sendJson(res, 404, { ok: false, error: 'קובץ הספר המוכן טרם נוצר.' });
      }
      exec(`start "" "${PDF_PATH}"`);
      return sendJson(res, 200, { ok: true });
    }

    if (req.method === 'GET' && pathname === '/api/fonts') {
      const list = fs.readdirSync(FONTS_DIR)
        .filter(f => /\.(ttf|otf|woff2?)$/i.test(f))
        .sort((a, b) => a.localeCompare(b, 'he'))
        .map(name => {
          const st = fs.statSync(path.join(FONTS_DIR, name));
          return {
            name,
            sizeKb: Math.max(1, Math.round(st.size / 1024)),
          };
        });
      return sendJson(res, 200, { ok: true, fonts: list });
    }

    if (req.method === 'POST' && pathname === '/api/upload-font') {
      const body = await readBodyJson(req);
      const list = Array.isArray(body.files) ? body.files : [];
      const added = [];
      for (const item of list) {
        if (!item || !item.name || !item.base64) continue;
        const safeName = path.basename(item.name);
        if (!/\.(ttf|otf)$/i.test(safeName)) continue;
        const buf = Buffer.from(item.base64, 'base64');
        fs.writeFileSync(path.join(FONTS_DIR, safeName), buf);
        added.push(safeName);
      }
      return sendJson(res, 200, { ok: true, added });
    }

    if (req.method === 'POST' && pathname === '/api/delete-font') {
      const body = await readBodyJson(req);
      const safeName = path.basename(body.name || '');
      const target = path.join(FONTS_DIR, safeName);
      if (safeName && fs.existsSync(target)) {
        fs.unlinkSync(target);
      }
      return sendJson(res, 200, { ok: true });
    }

    if (req.method === 'POST' && pathname === '/api/open-fonts-folder') {
      exec(`explorer "${FONTS_DIR}"`);
      return sendJson(res, 200, { ok: true });
    }

    if (req.method === 'POST' && pathname === '/api/open-folder') {
      exec(`explorer "${INPUT_DIR}"`);
      return sendJson(res, 200, { ok: true });
    }

    if (req.method === 'POST' && pathname === '/api/package-zip') {
      const zipPath = createPortablePackage();
      exec(`explorer /select,"${zipPath}"`);
      return sendJson(res, 200, { ok: true, zipPath });
    }

    if (req.method === 'GET' && pathname === '/api/build') {
      if (isBuilding) {
        res.writeHead(409, { 'Content-Type': 'text/plain; charset=utf-8' });
        return res.end('תהליך בנייה כבר רץ ברקע.');
      }

      isBuilding = true;
      lastBuildLog = '';
      lastBuildCode = null;
      if (typeof req.setTimeout === 'function') req.setTimeout(0);
      if (typeof res.setTimeout === 'function') res.setTimeout(0);
      if (req.socket && typeof req.socket.setTimeout === 'function') req.socket.setTimeout(0);
      res.writeHead(200, {
        'Content-Type': 'text/event-stream; charset=utf-8',
        'Cache-Control': 'no-cache, no-transform',
        Connection: 'keep-alive',
        'X-Accel-Buffering': 'no',
      });
      if (typeof res.flushHeaders === 'function') res.flushHeaders();

      const sendEvent = (event, data) => {
        if (!res.writableEnded) {
          res.write(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`);
        }
      };
      const heartbeat = setInterval(() => {
        if (!res.writableEnded) res.write(': ping\n\n');
      }, 10000);

      const args = [];
      if (parsedUrl.searchParams.get('reclassify') === '1') args.push('--reclassify');
      if (parsedUrl.searchParams.get('reproofread') === '1') args.push('--reproofread');
      if (parsedUrl.searchParams.get('renotes') === '1') args.push('--renotes');

      const spawnArgs = process.pkg ? [process.argv[1], '--run-build', ...args] : [BUILD_SCRIPT, ...args];
      const child = spawn(process.execPath, spawnArgs, { cwd: ROOT });

      child.stdout.on('data', chunk => {
        const txt = chunk.toString('utf8');
        appendBuildLog(txt);
        sendEvent('log', txt);
      });
      child.stderr.on('data', chunk => {
        const txt = chunk.toString('utf8');
        appendBuildLog(txt);
        sendEvent('log', txt);
      });

      child.on('close', code => {
        clearInterval(heartbeat);
        isBuilding = false;
        lastBuildCode = code;
        const pdfExists = fs.existsSync(PDF_PATH);
        let desktopCopyPath = '';
        if (code === 0 && pdfExists) {
          const cfg = { ...DEFAULT_CONFIG, ...readJsonSafe(CONFIG_PATH, {}) };
          if (cfg.copyPdfToDesktop !== false) {
            try {
              const userProfile = process.env.USERPROFILE || '';
              const desktopDir = path.join(userProfile, 'Desktop');
              if (userProfile && fs.existsSync(desktopDir)) {
                const safeTitle = (cfg.bookTitle || 'ספר_מעומד').replace(/[\\/:*?"<>|]/g, '_').trim() || 'ספר_מעומד';
                desktopCopyPath = path.join(desktopDir, `${safeTitle}.pdf`);
                fs.copyFileSync(PDF_PATH, desktopCopyPath);
                sendEvent('log', `\nעותק של הספר נשמר גם בשולחן העבודה: ${desktopCopyPath}\n`);
              }
            } catch (copyErr) {
              sendEvent('log', `\n[!] לא ניתן להעתיק לשולחן העבודה (${copyErr.message})\n`);
            }
          }
          if (parsedUrl.searchParams.get('autoOpen') !== '0') {
            exec(`start "" "${PDF_PATH}"`);
          }
        }
        sendEvent('done', { code, pdfExists, desktopCopyPath });
        res.end();
      });

      req.on('close', () => { clearInterval(heartbeat); });
      return;
    }

    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Not Found');
  } catch (err) {
    sendJson(res, 500, { ok: false, error: err.message });
  }
});

// מונע מ-Node.js לנתק בנייה ארוכה (500+ קבצים) אחרי 5 דקות (ברירת המחדל של requestTimeout)
server.requestTimeout = 0;
server.headersTimeout = 0;
server.keepAliveTimeout = 0;

const IS_SILENT = process.argv.includes('--silent');

server.on('error', (err) => {
  if (err && err.code === 'EADDRINUSE') {
    const url = `http://127.0.0.1:${PORT}`;
    if (!IS_SILENT) {
      console.log(`הממשק כבר פועל ברקע — פותח דפדפן בכתובת: ${url}`);
      exec(`start "" "${url}"`);
    }
    process.exit(0);
  }
  console.error(err);
  process.exit(1);
});

server.listen(PORT, '127.0.0.1', () => {
  const url = `http://127.0.0.1:${PORT}`;
  console.log(`הממשק הגרפי פעיל בכתובת: ${url}`);
  if (!IS_SILENT) {
    exec(`start "" "${url}"`);
  }
});
