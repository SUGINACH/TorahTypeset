#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2 — BASELINE HARNESS patch for a *working copy* of the legacy build.js
(never applied to the repository's build.js).

Purpose: run the legacy pipeline with the frozen caches and without any AI call.
  1. TT_FORCE_CACHE=1  -> apply the proofread cache / section-note cache even when
     the "size_mtime" signature no longer matches (a git checkout changes mtimes)
     and even when no API key is present; the Gemini branch stays unreachable.
  2. TT_DUMP_MODEL=<path> -> write the assembled content model (the `items`
     array: file, docType, meta, doc) to JSON so the RED engine can be fed the
     very same model later.

Every anchor must occur exactly once; otherwise the script exits with an error
and changes nothing.  A unified diff is written next to the patched file.

Usage: stage2_harness_patch.py <working-copy>/build.js
"""
import difflib
import os
import sys

path = sys.argv[1]
with open(path, encoding="utf-8") as f:
    orig = f.read()
src = orig


def rep(old, new):
    global src
    n = src.count(old)
    if n != 1:
        sys.exit(f"HARNESS PATCH FAILED: anchor found {n} times (expected 1): {old[:70]!r}")
    src = src.replace(old, new)


HAS_AI = "  const hasAi = Boolean(process.env.GEMINI_API_KEY || config.geminiApiKey);\n"
rep(HAS_AI, HAS_AI + "  const TT_FORCE_CACHE = process.env.TT_FORCE_CACHE === '1'; // BASELINE HARNESS: frozen caches, no AI\n")

PROOF_HEAD = "      if (proofCache[file] && proofCache[file].sig === fileSig) {\n"
rep(PROOF_HEAD, "      if (proofCache[file] && (TT_FORCE_CACHE || proofCache[file].sig === fileSig)) {\n")
GATE_MAIN = "    if (hasAi && config.autoProofread && docType !== 'haskama') {\n"
GATE_2 = "    if (hasAi && config.autoProofread) {\n"
if src.count(GATE_MAIN) == 1:
    rep(GATE_MAIN, "    if (config.autoProofread && docType !== 'haskama' && (hasAi || (TT_FORCE_CACHE && proofCache[file]))) {\n")
else:
    rep(GATE_2, "    if (config.autoProofread && (hasAi || (TT_FORCE_CACHE && proofCache[file]))) {\n")

NOTES = "      const cachedNotes = notesCache[file] && notesCache[file].sig === fileSig && notesCache[file].notes;\n"
if src.count(NOTES) == 1:
    rep(NOTES, "      const cachedNotes = notesCache[file] && (TT_FORCE_CACHE || notesCache[file].sig === fileSig) && notesCache[file].notes;\n")

for push in ("    items.push({ file, docType, meta: plan[file], doc: parsedDoc });\n  }\n",
             "    items.push({ file, meta: plan[file], doc: parsedDoc });\n  }\n"):
    if src.count(push) == 1:
        rep(push, push + "  if (process.env.TT_DUMP_MODEL) fs.writeFileSync(process.env.TT_DUMP_MODEL, JSON.stringify(items, null, 1), 'utf8'); // BASELINE HARNESS: content-model dump\n")
        break
else:
    sys.exit("HARNESS PATCH FAILED: items.push anchor not found")

if "await proofreadWithGemini" in src:
    # the AI call must be unreachable when TT_FORCE_CACHE is set without a key
    assert "(hasAi || (TT_FORCE_CACHE && proofCache[file]))" in src

with open(path, "w", encoding="utf-8") as f:
    f.write(src)
diff = difflib.unified_diff(orig.splitlines(True), src.splitlines(True), "build.js (branch file)", "build.js (baseline harness)")
patch_path = path + ".baseline-harness.patch"
with open(patch_path, "w", encoding="utf-8") as f:
    f.writelines(diff)
print("harness patch applied:", os.path.basename(path), "| diff:", os.path.basename(patch_path))
