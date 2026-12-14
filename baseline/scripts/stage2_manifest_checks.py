#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2 — small follow-up checks on the source manifest.

1. Why does exact-name matching give 137 plan entries without a DOCX while the
   normalised Stage 1 comparison gave 136?  Prints the entries that only match
   after normalisation.
2. Which of the old book's 138 simanim have their DOCX in the repo, and how
   were they matched to the proofread cache.
3. Legacy build timing/consistency: how many of the 353 RED siman headings
   (large-font spans in the RED PDF) can be matched to a source file.

Usage: stage2_manifest_checks.py <wt-main> <wt-red> <baseline-out-dir>
"""
import csv
import json
import os
import re
import sys
import unicodedata

import fitz

WT_MAIN, WT_RED, OUT = sys.argv[1:4]


def norm_name(s):
    s = unicodedata.normalize("NFKC", s)
    for ch in "\u200f\u200e\u061c\u200b":
        s = s.replace(ch, "")
    s = re.sub(r"\.docx$", "", s, flags=re.I)
    for a, b in (("״", '"'), ("″", '"'), ("''", '"'), ("׳", "'"), ("’", "'"), ("‘", "'")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def norm_q(s):
    s = unicodedata.normalize("NFKC", s or "")
    for ch in "\u200f\u200e\u061c\u200b":
        s = s.replace(ch, "")
    s = re.sub(r"\\label\{[^}]*\}", "", s)
    s = re.sub(r"\\pageref\{[^}]*\}", "", s)
    s = re.sub(r"\\[A-Za-z@]+", "", s)
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"^(שאלה|תשובה)\s*[:：]\s*", "", s)
    return re.sub(r"\s+", " ", s).strip()


plan = json.load(open(os.path.join(WT_MAIN, "book-plan.json"), encoding="utf-8"))
proof = json.load(open(os.path.join(WT_MAIN, "proofread-cache.json"), encoding="utf-8"))
docx_dir = os.path.join(WT_RED, "input_docx")
docx = sorted(f for f in os.listdir(docx_dir) if f.lower().endswith(".docx"))
docx_norm = {}
for f in docx:
    docx_norm.setdefault(norm_name(f), []).append(f)

print("== 1. plan entries without DOCX by exact name, but present after normalisation")
missing_exact = [k for k in plan if k not in set(docx)]
only_norm = [(k, docx_norm[norm_name(k)]) for k in missing_exact if norm_name(k) in docx_norm]
for k, v in only_norm:
    print("  plan key:", repr(k), "-> docx:", [repr(x) for x in v])
print("  count:", len(only_norm), "| exact-missing:", len(missing_exact))

print("== 2. old book's simanim whose DOCX is in the repo")
with open(os.path.join(OUT, "legacy-book-simanim.csv"), encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
by = {}
for r in rows:
    by[r["matched_by"]] = by.get(r["matched_by"], 0) + 1
print("  matched_by:", by)
for r in rows:
    if r["docx_present_in_2.0.0RED"] != "no":
        print("  ", r["label"], "|", r["proof_cache_file"], "|", r["docx_present_in_2.0.0RED"])
labels = [r["label"] for r in rows]
print("  labels first/last:", labels[:3], labels[-3:])

print("== 3. RED PDF: large-font spans (candidate siman headings)")
red = fitz.open(os.path.join(WT_RED, "book.pdf"))
hist = {}
for page in red:
    d = page.get_text("dict")
    for blk in d["blocks"]:
        for ln in blk.get("lines", []):
            for sp in ln["spans"]:
                key = (sp["font"], round(sp["size"], 1))
                hist[key] = hist.get(key, 0) + len(sp["text"])
for k in sorted(hist, key=lambda k: -hist[k])[:12]:
    print("  ", k, hist[k])
