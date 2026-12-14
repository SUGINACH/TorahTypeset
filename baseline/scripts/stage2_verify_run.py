#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2 — verify a legacy pipeline run: were the frozen caches really used,
and was no AI call made?

Checks, for every item of the dumped content model:
  * questionLatex / answerPars equal the proofread-cache entry of the same file
  * section notes equal the section-notes-cache entry
  * meta equals the book-plan entry of the source branch
and prints the QA report's key figures and the run console's mode lines.

Usage: stage2_verify_run.py <run-dir> <source-worktree>
"""
import json
import os
import sys

RUN, SRC = sys.argv[1:3]


def load(p):
    if not os.path.exists(p):  # e.g. branch 2 has no section-notes cache and writes no QA report
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


items = load(os.path.join(RUN, "content-model.json"))
proof = load(os.path.join(SRC, "proofread-cache.json"))
notes = load(os.path.join(SRC, "section-notes-cache.json"))
plan = load(os.path.join(SRC, "book-plan.json"))
qa = load(os.path.join(RUN, "qa-report.json"))

res = {"items": len(items), "proof_equal": 0, "proof_in_cache": 0, "notes_equal": 0, "notes_in_cache": 0,
       "meta_equal": 0, "meta_in_plan": 0, "types": {}, "files_without_proof_entry": [], "files_without_notes_entry": []}
for it in items:
    f = it["file"]
    doc = it["doc"]
    res["types"][it.get("docType", "(n/a)")] = res["types"].get(it.get("docType", "(n/a)"), 0) + 1
    if f in proof:
        res["proof_in_cache"] += 1
        if doc.get("questionLatex") == proof[f].get("questionLatex") and doc.get("answerPars") == proof[f].get("answerPars"):
            res["proof_equal"] += 1
    else:
        res["files_without_proof_entry"].append(f)
    if f in notes:
        res["notes_in_cache"] += 1
        if (doc.get("sectionNotes") or {}) == (notes[f].get("notes") or {}):
            res["notes_equal"] += 1
    else:
        res["files_without_notes_entry"].append(f)
    if f in plan:
        res["meta_in_plan"] += 1
        if it["meta"] == plan[f]:
            res["meta_equal"] += 1

console = open(os.path.join(RUN, "run.console.log"), encoding="utf-8", errors="replace").read()
res["console_mode_lines"] = [l for l in console.splitlines() if "מצב סיווג" in l or "(AI)" in l or "מגיה (AI)" in l][:5]
res["console_ai_calls"] = console.count("מגיה (AI)") + console.count("ציוני קטעים (AI)")
res["console_gemini_errors"] = console.count("Gemini") + console.count("fetch failed") + console.count("ENOTFOUND")
res["qa_keys"] = list(qa.keys())
for k in ("generatedAt", "totalFiles", "totalSimanim", "totalPages", "buildSeconds", "conservation", "contentPreserved", "status", "layoutHash"):
    if k in qa:
        res["qa_" + k] = qa[k]
res["pdf_bytes"] = os.path.getsize(os.path.join(RUN, "book.pdf")) if os.path.exists(os.path.join(RUN, "book.pdf")) else None
res["tex_bytes"] = os.path.getsize(os.path.join(RUN, "book.tex")) if os.path.exists(os.path.join(RUN, "book.tex")) else None
out = os.path.join(RUN, "run-verification.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
