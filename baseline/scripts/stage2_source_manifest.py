#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2 — baseline/source-manifest.csv and the §2.4 corpus questions.

Cross-references, by file name:
  * the 528 DOCX files committed in 2.0.0RED/input_docx
  * main/book-plan.json            (classification cache)
  * main/proofread-cache.json     (proofread text, keyed by "size_mtime" signature)
  * main/section-notes-cache.json (side notes)
  * the 138 \\simanheader questions of the saved main/book.tex (the old book)

Nothing is modified; values of config files are not read.

Usage: stage2_source_manifest.py <wt-main> <wt-red> <baseline-out-dir>
"""
import csv
import hashlib
import json
import os
import re
import sys
import unicodedata

WT_MAIN, WT_RED, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    for ch in "\u200f\u200e\u061c\u200b":
        s = s.replace(ch, "")
    s = re.sub(r"\\label\{[^}]*\}", "", s)
    s = re.sub(r"\\pageref\{[^}]*\}", "", s)
    s = re.sub(r"\\[A-Za-z@]+", "", s)
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"^(שאלה|תשובה)\s*[:：]\s*", "", s)
    return re.sub(r"\s+", " ", s).strip()


plan = load(os.path.join(WT_MAIN, "book-plan.json"))
proof = load(os.path.join(WT_MAIN, "proofread-cache.json"))
notes = load(os.path.join(WT_MAIN, "section-notes-cache.json"))
DOCX_DIR = os.path.join(WT_RED, "input_docx")
docx_files = sorted(f for f in os.listdir(DOCX_DIR) if f.lower().endswith(".docx"))

rows = []
for name in docx_files:
    full = os.path.join(DOCX_DIR, name)
    st = os.stat(full)
    h = hashlib.sha256()
    with open(full, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    sig = f"{st.st_size}_{int(st.st_mtime)}"
    pe, pf, pn = plan.get(name), proof.get(name), notes.get(name)
    rows.append({
        "file": name, "size_bytes": st.st_size, "sha256": h.hexdigest(),
        "in_book_plan": "yes" if pe else "no",
        "plan_docType": pe.get("docType", "") if pe else "",
        "plan_part": pe.get("part", "") if pe else "",
        "plan_halacha": pe.get("halacha", "") if pe else "",
        "plan_saSiman": pe.get("saSiman", "") if pe else "",
        "in_proofread_cache": "yes" if pf else "no",
        "proof_sig_matches_checkout": "yes" if pf and pf.get("sig") == sig else "no",
        "in_section_notes_cache": "yes" if pn else "no",
        "notes_count": len(pn.get("notes", {})) if pn else 0,
        "classification_source_without_ai": ("book-plan.json" if pe else ("detectDocTypeFromName (not shut)" if "הסכמ" in name or "הקדמ" in name else "classifyOffline (keywords)")),
    })
with open(os.path.join(OUT, "source-manifest.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

# ---------------------------------------------------------------- the old book's 138 simanim
tex = open(os.path.join(WT_MAIN, "book.tex"), encoding="utf-8").read()
tex = tex[tex.index("\\begin{document}"):]  # body only: skip the macro definitions in the preamble


def read_arg(s, i):
    """read one {…} argument starting at s[i] == '{' (balanced)"""
    assert s[i] == "{"
    depth, j = 0, i
    while j < len(s):
        if s[j] == "{" and s[j - 1] != "\\":
            depth += 1
        elif s[j] == "}" and s[j - 1] != "\\":
            depth -= 1
            if depth == 0:
                return s[i + 1: j], j + 1
        j += 1
    raise ValueError("unbalanced")


simanim = []
for m in re.finditer(r"\\simanheader\{", tex):
    label, j = read_arg(tex, m.end() - 1)
    question, j = read_arg(tex, j)
    simanim.append({"label": label, "question": question})
proof_by_q = {}
for fname, e in proof.items():
    proof_by_q.setdefault(norm(e.get("questionLatex", "")), []).append(fname)
docx_set = {r["file"] for r in rows}
legacy_rows = []
for s in simanim:
    key = norm(s["question"])
    exact = [f for f, e in proof.items() if e.get("questionLatex", "") == s["question"]]
    matches = exact or proof_by_q.get(key, [])
    in_docx = [f for f in matches if f in docx_set]
    legacy_rows.append({
        "label": s["label"], "question_head": s["question"][:70],
        "proof_cache_file": ";".join(matches[:3]),
        "matched_by": "exact questionLatex" if exact else ("normalised question" if matches else "no match"),
        "docx_present_in_2.0.0RED": ";".join(in_docx[:3]) if in_docx else "no",
    })
with open(os.path.join(OUT, "legacy-book-simanim.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(legacy_rows[0].keys()))
    w.writeheader()
    w.writerows(legacy_rows)

n_docx = len(rows)
in_plan = [r for r in rows if r["in_book_plan"] == "yes"]
in_proof = [r for r in rows if r["in_proofread_cache"] == "yes"]
in_notes = [r for r in rows if r["in_section_notes_cache"] == "yes"]
both = [r for r in rows if r["in_book_plan"] == "yes" and r["in_proofread_cache"] == "yes"]
sig_ok = [r for r in rows if r["proof_sig_matches_checkout"] == "yes"]
plan_without_docx = [k for k in plan if k not in docx_set]
proof_without_docx = [k for k in proof if k not in docx_set]
legacy_matched = [l for l in legacy_rows if l["proof_cache_file"]]
legacy_in_docx = [l for l in legacy_rows if l["docx_present_in_2.0.0RED"] != "no"]
by_dt = {}
for k in plan_without_docx:
    by_dt[plan[k].get("docType", "(none)")] = by_dt.get(plan[k].get("docType", "(none)"), 0) + 1
front = [r for r in rows if r["plan_docType"] in ("haskama", "hakdama", "maamar")]

summary = {
    "docx_files": n_docx,
    "docx_in_plan": len(in_plan), "docx_in_proof_cache": len(in_proof), "docx_in_notes_cache": len(in_notes),
    "docx_in_plan_and_proof": len(both),
    "docx_proof_sig_matches_checkout": len(sig_ok),
    "plan_entries": len(plan), "plan_entries_without_docx": len(plan_without_docx), "plan_entries_without_docx_by_docType": by_dt,
    "proof_entries": len(proof), "proof_entries_without_docx": len(proof_without_docx),
    "notes_entries": len(notes),
    "docx_front_matter": [(r["file"], r["plan_docType"]) for r in front],
    "legacy_book_simanim": len(simanim),
    "legacy_simanim_matched_to_proof_cache": len(legacy_matched),
    "legacy_simanim_whose_docx_is_in_repo": len(legacy_in_docx),
}
with open(os.path.join(OUT, "source-manifest-summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))
