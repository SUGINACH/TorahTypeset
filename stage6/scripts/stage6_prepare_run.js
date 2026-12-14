#!/usr/bin/env node
// Stage 6 harness — prepare an isolated run directory for the RED pipeline
// (the unmodified `node build.js --from-caches`) on the same simanim as the
// legacy book that was measured in stages 3–4.
//
// usage: stage6_prepare_run.js <wt-main> <list-csv> <run-dir> <overrides.json|->
//   <wt-main>      work tree of branch main (source of the caches and of the config
//                  the measured legacy book was built with)
//   <list-csv>     baseline/legacy-book-simanim.csv (column proof_cache_file)
//   <run-dir>      directory that receives the filtered caches and the config
//   <overrides>    JSON object merged into the config ("-" = none)
//
// The API key is blanked in the run copy of the config: no AI call can happen.
'use strict';
const fs = require('fs');
const path = require('path');

const [wtMain, listCsv, runDir, overridesArg] = process.argv.slice(2);
if (!wtMain || !listCsv || !runDir) {
  console.error('usage: stage6_prepare_run.js <wt-main> <list-csv> <run-dir> <overrides.json|->');
  process.exit(2);
}

function parseCsvLine(line) {
  const out = [];
  let cur = '', q = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) {
      if (c === '"') { if (line[i + 1] === '"') { cur += '"'; i++; } else q = false; }
      else cur += c;
    } else if (c === '"') q = true;
    else if (c === ',') { out.push(cur); cur = ''; }
    else cur += c;
  }
  out.push(cur);
  return out;
}

const lines = fs.readFileSync(listCsv, 'utf8').replace(/^\uFEFF/, '').split(/\r?\n/).filter(Boolean);
const head = parseCsvLine(lines[0]);
const col = head.indexOf('proof_cache_file');
if (col < 0) throw new Error('column proof_cache_file not found in ' + listCsv);
const files = lines.slice(1).map(l => parseCsvLine(l)[col]).filter(Boolean);

const plan = JSON.parse(fs.readFileSync(path.join(wtMain, 'book-plan.json'), 'utf8'));
const proof = JSON.parse(fs.readFileSync(path.join(wtMain, 'proofread-cache.json'), 'utf8'));
const notes = JSON.parse(fs.readFileSync(path.join(wtMain, 'section-notes-cache.json'), 'utf8'));
const config = JSON.parse(fs.readFileSync(path.join(wtMain, 'config.json'), 'utf8'));

const want = new Set(files);
const pick = (obj) => Object.fromEntries(Object.entries(obj).filter(([k]) => want.has(k)));
const fPlan = pick(plan), fProof = pick(proof), fNotes = pick(notes);
const missingProof = files.filter(f => !proof[f]);
const missingPlan = files.filter(f => !plan[f]);

fs.mkdirSync(path.join(runDir, 'input_docx'), { recursive: true });
fs.writeFileSync(path.join(runDir, 'book-plan.json'), JSON.stringify(fPlan, null, 2));
fs.writeFileSync(path.join(runDir, 'proofread-cache.json'), JSON.stringify(fProof, null, 2));
fs.writeFileSync(path.join(runDir, 'section-notes-cache.json'), JSON.stringify(fNotes, null, 2));

config.geminiApiKey = '';
let overrides = {};
if (overridesArg && overridesArg !== '-') overrides = JSON.parse(fs.readFileSync(overridesArg, 'utf8'));
const runConfig = { ...config, ...overrides };
fs.writeFileSync(path.join(runDir, 'config.json'), JSON.stringify(runConfig, null, 2));

console.log(JSON.stringify({
  listed: files.length, plan: Object.keys(fPlan).length, proof: Object.keys(fProof).length,
  notes: Object.keys(fNotes).length, missingProof: missingProof.length, missingPlan: missingPlan.length,
  overrides: Object.keys(overrides), fontName: runConfig.fontName, headingFontName: runConfig.headingFontName,
  fontSize: runConfig.fontSize, columns: runConfig.columns,
}));
