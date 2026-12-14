#!/usr/bin/env node
// Stage 6 harness — apply one NAMED experimental patch to the copy of the
// adapter (red-renderer.js) inside a run directory. The repository clone is
// never modified; every patch is an exact-string replacement that must match
// exactly once, so a changed source fails loudly instead of silently not
// applying.
//
// usage: node stage6_patch_run.js <run-dir> <patch-name> [<patch-name> ...]
'use strict';
const fs = require('fs');
const path = require('path');

const PATCHES = {
  // let a run config carry raw RED settings (key __redSettings) for experiments
  'x0-red-overrides': {
    find: "  const settings = { ...getDefaultSettings(), ...configToRedSettings(config, fonts, geoSpec) };\n",
    replace: "  const settings = { ...getDefaultSettings(), ...configToRedSettings(config, fonts, geoSpec), ...(config.__redSettings || {}) };\n",
  },
  // measure words with the real font metrics: also register every alias in the
  // canonical font resolver (the one measureItem / resolveStyleFor consult)
  'x1-resolver': {
    find: "    const res = registerFont(name, bytes);\n    if (!res.ok) throw new Error(`רישום גופן נכשל (${name}/${file}): ${res.error}`);\n",
    replace: "    const res = registerFont(name, bytes);\n    if (!res.ok) throw new Error(`רישום גופן נכשל (${name}/${file}): ${res.error}`);\n    const rr = require('./red-engine/typography/font-resolver').registerFont(name, bytes, { face: name, source: 'tt-fonts' });\n    if (!rr.ok) throw new Error(`resolver registration failed (${name}/${file}): ${rr.message}`);\n    console.log('x1-resolver', name, file, rr.fontId);\n",
  },
};

const [runDir, ...names] = process.argv.slice(2);
if (!runDir || !names.length) {
  console.error('usage: stage6_patch_run.js <run-dir> <patch-name> [...]   known: ' + Object.keys(PATCHES).join(', '));
  process.exit(2);
}
const file = path.join(runDir, 'red-renderer.js');
let src = fs.readFileSync(file, 'utf8');
for (const name of names) {
  const p = PATCHES[name];
  if (!p) { console.error('unknown patch: ' + name); process.exit(2); }
  const count = src.split(p.find).length - 1;
  if (count !== 1) { console.error(`patch ${name}: expected exactly 1 match, found ${count}`); process.exit(3); }
  src = src.replace(p.find, p.replace);
  console.log('applied', name);
}
fs.writeFileSync(file, src);
