if (process.argv.includes('--run-build')) { require('./build.js'); return; }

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
  copyPdfToDesktop: true,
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
        pdfExists: fs.existsSync(PDF_PATH),
        isBuilding,
      });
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
      res.writeHead(200, {
        'Content-Type': 'text/event-stream; charset=utf-8',
        'Cache-Control': 'no-cache',
        Connection: 'keep-alive',
      });

      const sendEvent = (event, data) => {
        res.write(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`);
      };

      const args = [];
      if (parsedUrl.searchParams.get('reclassify') === '1') args.push('--reclassify');
      if (parsedUrl.searchParams.get('reproofread') === '1') args.push('--reproofread');

      const child = spawn(process.execPath, process.pkg ? [process.argv[1], '--run-build', ...args] : [BUILD_SCRIPT, ...args], { cwd: ROOT });

      child.stdout.on('data', chunk => sendEvent('log', chunk.toString('utf8')));
      child.stderr.on('data', chunk => sendEvent('log', chunk.toString('utf8')));

      child.on('close', code => {
        isBuilding = false;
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

      req.on('close', () => {});
      return;
    }

    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Not Found');
  } catch (err) {
    sendJson(res, 500, { ok: false, error: err.message });
  }
});

server.on('error', (err) => {
  if (err && err.code === 'EADDRINUSE') {
    const url = `http://127.0.0.1:${PORT}`;
    console.log(`הממשק כבר פועל ברקע — פותח דפדפן בכתובת: ${url}`);
    exec(`start "" "${url}"`);
    process.exit(0);
  }
  console.error(err);
  process.exit(1);
});

server.listen(PORT, '127.0.0.1', () => {
  const url = `http://127.0.0.1:${PORT}`;
  console.log(`הממשק הגרפי פעיל בכתובת: ${url}`);
  exec(`start "" "${url}"`);
});
