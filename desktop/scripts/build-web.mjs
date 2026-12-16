// מייצר את desktop/dist מתוך קוד המקור הקיים, בלי לשנות אותו.
import * as esbuild from 'esbuild';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const here = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const root = path.resolve(here, '..');
const dist = path.join(here, 'dist');
fs.rmSync(dist, { recursive: true, force: true });
fs.mkdirSync(path.join(dist, 'seed-fonts'), { recursive: true });

function patch(src, find, repl, what) {
  if (src.split(find).length !== 2) throw new Error(`patch "${what}" did not match exactly once`);
  return src.replace(find, () => repl);
}
const shim = f => path.join(here, 'src/shims', f);
const nm = { nodePaths: [path.join(here, 'node_modules')] };

await esbuild.build({
  ...nm,
  entryPoints: [path.join(here, 'src/worker.js')],
  outfile: path.join(dist, 'build-worker.js'),
  bundle: true, platform: 'browser', format: 'iife', target: 'chrome110', charset: 'utf8',
  define: { __dirname: '"/app"' },
  inject: [shim('globals.js')],
  alias: {
    fs: shim('fs.js'), crypto: shim('crypto.js'), zlib: shim('zlib.js'),
    'adm-zip': shim('adm-zip.js'), child_process: shim('child_process.js'), path: 'path-browserify',
  },
  plugins: [{
    name: 'build-entry',
    setup(b) {
      b.onLoad({ filter: /[\\/]build\.js$/ }, a => a.path === path.join(root, 'build.js') ? {
        contents: patch(fs.readFileSync(a.path, 'utf8'), 'main().catch(', 'module.exports = main().catch(', 'build.js main'),
        loader: 'js',
      } : null);
    },
  }],
  logLevel: 'error',
});

// ברירות המחדל והפרופילים נלקחים מ-ui-server.js — מקור אמת יחיד.
const server = fs.readFileSync(path.join(root, 'ui-server.js'), 'utf8');
const from = server.indexOf('const DEFAULT_CONFIG = {'), to = server.indexOf('function loadAllProfiles()');
if (from < 0 || to < from) throw new Error('could not locate defaults in ui-server.js');
await esbuild.build({
  entryPoints: [path.join(here, 'src/bridge.js')],
  outfile: path.join(dist, 'bridge.js'),
  bundle: true, platform: 'browser', format: 'iife', target: 'chrome110', charset: 'utf8',
  plugins: [{
    name: 'server-defaults',
    setup(b) {
      b.onResolve({ filter: /^virtual:server-defaults$/ }, a => ({ path: a.path, namespace: 'v' }));
      b.onLoad({ filter: /.*/, namespace: 'v' }, () => ({
        contents: server.slice(from, to) + '\nexport { DEFAULT_CONFIG, BUILTIN_PROFILES };', loader: 'js',
      }));
    },
  }],
  logLevel: 'error',
});

let html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
html = patch(html, 'frame.src = `/api/pdf?t=${Date.now()}#page=${p}`;', 'window.__ttLoadPdf(frame, p);', 'pdf viewer');
html = patch(html, '<head>', '<head>\n  <script src="bridge.js"></script>', 'bridge tag');
fs.writeFileSync(path.join(dist, 'index.html'), html);
fs.copyFileSync(path.join(root, '1.png'), path.join(dist, 'logo.png'));
const fonts = fs.readdirSync(path.join(root, 'fonts')).filter(f => /\.(ttf|otf)$/i.test(f));
for (const f of fonts) fs.copyFileSync(path.join(root, 'fonts', f), path.join(dist, 'seed-fonts', f));
fs.writeFileSync(path.join(dist, 'seed-fonts/index.json'), JSON.stringify(fonts));
console.log('dist ready:', fs.readdirSync(dist).join(', '));
