import './shims/globals.js';
const fs = require('fs');
const fmt = a => a.map(x => (x instanceof Error ? x.stack || x.message : typeof x === 'string' ? x : JSON.stringify(x))).join(' ');
const log = s => postMessage({ type: 'log', text: s });
let finished = false;
const done = code => { if (!finished) { finished = true; postMessage({ type: 'done', code }); } };
console.log = console.info = (...a) => log(fmt(a) + '\n');
console.warn = console.error = (...a) => log(fmt(a) + '\n');
class ExitSignal extends Error {}
globalThis.process = {
  argv: [], env: {}, versions: {}, platform: 'browser',
  cwd: () => '/app',
  nextTick: (f, ...a) => queueMicrotask(() => f(...a)),
  stdout: { write: s => { log(String(s)); return true; } },
  exit(code) { done(code || 0); throw new ExitSignal(); },
};
addEventListener('unhandledrejection', e => {
  if (!(e.reason instanceof ExitSignal)) { log(String(e.reason && e.reason.stack || e.reason)); done(1); }
});
onmessage = async e => {
  fs.__load(e.data.files);
  process.argv = ['webview', 'build.js', ...e.data.args];
  try {
    await require('../../build.js');
    done(0);
  } catch (err) {
    if (!(err instanceof ExitSignal)) { log('\nשגיאה: ' + (err && err.stack || err)); done(1); }
  }
};
