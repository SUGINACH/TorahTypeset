// מחליף את ui-server.js: אותם נתיבי /api/*, מעל פקודות Tauri במקום שרת HTTP.
import { DEFAULT_CONFIG, BUILTIN_PROFILES } from 'virtual:server-defaults';
const invoke = (...a) => window.__TAURI__.core.invoke(...a);
const td = new TextDecoder(), te = new TextEncoder();
const ls = dir => invoke('ls', { dir });
const read = async path => new Uint8Array(await invoke('read', { path }));
const write = (path, bytes) => invoke('write', bytes, { headers: { path: encodeURIComponent(path) } });
const remove = path => invoke('remove', { path });
const readJson = async (path, fallback) => {
  try { return JSON.parse(td.decode(await read(path)).replace(/^﻿/, '')); } catch { return fallback; }
};
const writeJson = (path, obj) => write(path, te.encode(JSON.stringify(obj, null, 2)));
const base = n => String(n || '').split(/[\\/]/).pop();
const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const isDocx = f => f.toLowerCase().endsWith('.docx') && !f.startsWith('~$');
const builtinIds = new Set(BUILTIN_PROFILES.map(p => p.id));

const ready = (async () => {
  if ((await ls('fonts')).length === 0) {
    const names = await (await nativeFetch('seed-fonts/index.json')).json();
    for (const n of names) {
      const r = await nativeFetch('seed-fonts/' + encodeURIComponent(n));
      await write('fonts/' + n, new Uint8Array(await r.arrayBuffer()));
    }
  }
  if (!(await ls('')).some(f => f.name === 'config.json')) await writeJson('config.json', DEFAULT_CONFIG);
})();

let isBuilding = false, lastBuildLog = '', lastBuildCode = null;
const config = async () => ({ ...DEFAULT_CONFIG, ...(await readJson('config.json', {})) });
const profiles = async () => {
  const saved = await readJson('style-profiles.json', { profiles: [] });
  return [...BUILTIN_PROFILES, ...(saved.profiles || []).filter(p => p && p.id && !builtinIds.has(p.id))];
};
const saveProfiles = all => writeJson('style-profiles.json',
  { profiles: [BUILTIN_PROFILES[0], ...all.filter(p => p && p.id && !builtinIds.has(p.id))] });
const pdfExists = async () => (await ls('')).some(f => f.name === 'book.pdf');
const byName = (a, b) => a.name.localeCompare(b.name, 'he', { numeric: true });
async function upload(body, dir, ok) {
  const added = [];
  for (const item of body.files || []) {
    if (!item || !item.name || !item.base64) continue;
    const name = base(item.name);
    if (!ok(name)) continue;
    await write(`${dir}/${name}`, b64(item.base64));
    added.push(name);
  }
  return json({ ok: true, added });
}
async function removeIn(dir, body) {
  const name = base(body.name);
  if (name && (await ls(dir)).some(f => f.name === name)) await remove(`${dir}/${name}`);
  return json({ ok: true });
}

const routes = {
  'GET /api/state': async () => {
    const plan = await readJson('book-plan.json', {});
    const files = (await ls('input_docx')).filter(f => isDocx(f.name)).sort(byName)
      .map(f => ({ name: f.name, sizeKb: Math.max(1, Math.round(f.size / 1024)), meta: plan[f.name] || null }));
    return json({ config: await config(), plan, files, profiles: await profiles(),
      qaReport: await readJson('qa-report.json', null), pdfExists: await pdfExists(),
      isBuilding, lastBuildLog, lastBuildCode });
  },
  'GET /api/qa': async () => json({ ok: true, qaReport: await readJson('qa-report.json', null) }),
  'GET /api/profiles': async () => json({ ok: true, profiles: await profiles() }),
  'POST /api/profiles/save': async body => {
    const name = String(body.name || '').trim();
    if (!name) return json({ ok: false, error: 'נא להזין שם לפרופיל.' }, 400);
    let id = String(body.id || '').trim();
    if (!id || builtinIds.has(id)) id = 'custom_' + Date.now();
    const all = await profiles();
    const entry = { id, name, description: String(body.description || 'פרופיל עיצוב אישי שמור').trim(),
      locked: false, isPersonal: false, style: body.style && typeof body.style === 'object' ? body.style : {} };
    const i = all.findIndex(p => p.id === id);
    if (i >= 0) all[i] = entry; else all.push(entry);
    await saveProfiles(all);
    return json({ ok: true, profile: entry, profiles: await profiles() });
  },
  'POST /api/profiles/delete': async body => {
    const id = String(body.id || '').trim();
    if (!id || builtinIds.has(id)) return json({ ok: false, error: 'לא ניתן למחוק פרופיל מערכת או את הפרופיל האישי המוגן.' }, 400);
    await saveProfiles((await profiles()).filter(p => p.id !== id));
    return json({ ok: true, profiles: await profiles() });
  },
  'POST /api/config': async body => {
    const merged = { ...(await config()), ...body };
    await writeJson('config.json', merged);
    return json({ ok: true, config: merged });
  },
  'POST /api/plan': async body => { await writeJson('book-plan.json', body); return json({ ok: true }); },
  'POST /api/upload': body => upload(body, 'input_docx', isDocx),
  'POST /api/upload-font': body => upload(body, 'fonts', n => /\.(ttf|otf)$/i.test(n)),
  'POST /api/delete-file': body => removeIn('input_docx', body),
  'POST /api/delete-font': body => removeIn('fonts', body),
  'POST /api/delete-all-files': async () => {
    const files = (await ls('input_docx')).filter(f => isDocx(f.name));
    for (const f of files) await remove('input_docx/' + f.name);
    return json({ ok: true, deleted: files.length });
  },
  'GET /api/fonts': async () => json({ ok: true, fonts: (await ls('fonts'))
    .filter(f => /\.(ttf|otf|woff2?)$/i.test(f.name)).sort(byName)
    .map(f => ({ name: f.name, sizeKb: Math.max(1, Math.round(f.size / 1024)) })) }),
  'POST /api/reveal-pdf': async () => {
    if (!(await pdfExists())) return json({ ok: false, error: 'קובץ הספר המוכן טרם נוצר. לחץ קודם על "בנה ספר".' }, 404);
    await invoke('reveal', { path: 'book.pdf' });
    return json({ ok: true });
  },
  'POST /api/open-pdf': async () => {
    if (!(await pdfExists())) return json({ ok: false, error: 'קובץ הספר המוכן טרם נוצר.' }, 404);
    await invoke('open_path', { path: 'book.pdf' });
    return json({ ok: true });
  },
  'POST /api/open-folder': async () => { await invoke('open_path', { path: 'input_docx' }); return json({ ok: true }); },
  'POST /api/open-fonts-folder': async () => { await invoke('open_path', { path: 'fonts' }); return json({ ok: true }); },
};

const nativeFetch = window.fetch.bind(window);
window.fetch = async (input, init = {}) => {
  const url = new URL(typeof input === 'string' ? input : input.url || String(input), location.href);
  if (!url.pathname.startsWith('/api/')) return nativeFetch(input, init);
  const route = routes[`${(init.method || 'GET').toUpperCase()} ${url.pathname}`];
  if (!route) return json({ ok: false, error: 'Not Found: ' + url.pathname }, 404);
  try {
    await ready;
    return await route(init.body ? JSON.parse(init.body) : {});
  } catch (err) {
    return json({ ok: false, error: String(err && err.message || err) }, 500);
  }
};

async function snapshot() {
  const out = [];
  for (const f of await ls('')) if (f.name.endsWith('.json')) out.push({ path: f.name, mtimeMs: f.mtimeMs, data: await read(f.name) });
  for (const dir of ['fonts', 'input_docx'])
    for (const f of await ls(dir)) {
      if (dir === 'input_docx' && !isDocx(f.name)) continue;
      out.push({ path: `${dir}/${f.name}`, mtimeMs: f.mtimeMs, data: await read(`${dir}/${f.name}`) });
    }
  return out;
}

async function runBuild(params, emit) {
  isBuilding = true; lastBuildLog = ''; lastBuildCode = null;
  const log = t => { lastBuildLog = (lastBuildLog + t).slice(-35000); emit('log', t); };
  let code = 1, desktopCopyPath = '', worker;
  try {
    await ready;
    const args = ['reclassify', 'reproofread', 'renotes'].filter(k => params.get(k) === '1').map(k => '--' + k);
    const files = await snapshot();
    let disk = Promise.resolve();
    code = await new Promise((resolve, reject) => {
      worker = new Worker('build-worker.js');
      worker.onerror = e => reject(new Error(e.message || 'worker failed'));
      worker.onmessage = ({ data: m }) => {
        if (m.type === 'log') log(m.text);
        else if (m.type === 'write') disk = disk.then(() => write(m.path, m.data));
        else if (m.type === 'rename') disk = disk.then(() => invoke('rename', { from: m.from, to: m.to }));
        else if (m.type === 'done') disk.then(() => resolve(m.code), reject);
        if (m.type === 'write' || m.type === 'rename') disk.catch(reject);
      };
      worker.postMessage({ files, args });
    });
    if (code === 0 && await pdfExists()) {
      const cfg = await config();
      if (cfg.copyPdfToDesktop !== false) {
        try {
          const title = (cfg.bookTitle || 'ספר_מעומד').replace(/[\\/:*?"<>|]/g, '_').trim() || 'ספר_מעומד';
          desktopCopyPath = await invoke('desktop_copy', { name: `${title}.pdf` });
          log(`\nעותק של הספר נשמר גם בשולחן העבודה: ${desktopCopyPath}\n`);
        } catch (e) { log(`\n[!] לא ניתן להעתיק לשולחן העבודה (${e})\n`); }
      }
      if (params.get('autoOpen') !== '0') await invoke('open_path', { path: 'book.pdf' }).catch(e => log(`\n[!] ${e}\n`));
    }
  } catch (err) {
    code = 1;
    log('\nשגיאה: ' + (err && err.message || err) + '\n');
  } finally {
    if (worker) worker.terminate();
    isBuilding = false; lastBuildCode = code;
  }
  emit('done', { code, pdfExists: await pdfExists(), desktopCopyPath });
}

window.EventSource = class {
  constructor(url) {
    this.listeners = {}; this.closed = false; this.onerror = null;
    const u = new URL(url, location.href);
    const emit = (type, data) => {
      if (this.closed) return;
      (this.listeners[type] || []).forEach(f => f({ data: JSON.stringify(data) }));
    };
    if (isBuilding) queueMicrotask(() => this.onerror && this.onerror());
    else runBuild(u.searchParams, emit);
  }
  addEventListener(t, f) { (this.listeners[t] ||= []).push(f); }
  close() { this.closed = true; }
};

let pdfUrl = null;
window.__ttLoadPdf = async (frame, page) => {
  const bytes = await read('book.pdf');
  if (pdfUrl) URL.revokeObjectURL(pdfUrl);
  pdfUrl = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }));
  frame.src = `${pdfUrl}#page=${page}`;
};
