// מערכת קבצים וירטואלית בזיכרון ה-Worker. כל כתיבה נשלחת ל-main, שכותב לדיסק דרך Rust.
const ROOT = '/app/';
const files = new Map();
const rel = p => String(p).startsWith(ROOT) ? String(p).slice(ROOT.length) : String(p);
const enoent = p => Object.assign(new Error(`ENOENT: ${p}`), { code: 'ENOENT' });
const get = p => { const f = files.get(rel(p)); if (!f) throw enoent(p); return f; };
const isDir = p => {
  const r = rel(p);
  if (r === 'fonts' || r === 'input_docx' || String(p) === '/app') return true;
  for (const k of files.keys()) if (k.startsWith(r + '/')) return true;
  return false;
};
module.exports = {
  __load(list) {
    for (const f of list) files.set(f.path, { data: Buffer.from(f.data), mtimeMs: f.mtimeMs });
  },
  existsSync: p => files.has(rel(p)) || isDir(p),
  readFileSync(p, opt) {
    const enc = typeof opt === 'string' ? opt : opt && opt.encoding;
    const d = get(p).data;
    return enc ? d.toString(enc) : Buffer.from(d);
  },
  writeFileSync(p, data, opt) {
    const enc = typeof opt === 'string' ? opt : (opt && opt.encoding) || 'utf8';
    const buf = typeof data === 'string' ? Buffer.from(data, enc) : Buffer.from(data);
    files.set(rel(p), { data: buf, mtimeMs: Date.now() });
    postMessage({ type: 'write', path: rel(p), data: new Uint8Array(buf) });
  },
  renameSync(a, b) {
    files.set(rel(b), get(a));
    files.delete(rel(a));
    postMessage({ type: 'rename', from: rel(a), to: rel(b) });
  },
  mkdirSync() {},
  readdirSync(p) {
    const pre = rel(p) + '/';
    return [...files.keys()]
      .filter(k => k.startsWith(pre) && !k.slice(pre.length).includes('/'))
      .map(k => k.slice(pre.length)).sort();
  },
  statSync(p) {
    const f = get(p);
    return { size: f.data.length, mtimeMs: f.mtimeMs, isFile: () => true, isDirectory: () => false };
  },
};
