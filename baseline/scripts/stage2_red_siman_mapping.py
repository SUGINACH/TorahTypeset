#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2 — are the 353 simanim of the committed RED PDF a subset of the 528 DOCX?

Read-only identification step (no build, no typesetting):
  * counts the "סימן N" headings of the RED PDF
  * extracts the question paragraph that follows each heading (bold spans)
  * reads only the first paragraph of each DOCX (word/document.xml)
  * matches the two by word overlap (the RED text layer glues words to
    punctuation and its span order is not the reading order, so a bag-of-words
    comparison is the only reliable one)

Writes baseline/red-pdf-siman-headings.csv and a JSON summary.

Usage: stage2_red_siman_mapping.py <wt-main> <wt-red> <baseline-out-dir>
"""
import csv
import json
import os
import re
import sys
import unicodedata
import zipfile

import fitz

WT_MAIN, WT_RED, OUT = sys.argv[1:4]


def clean(s):
    s = unicodedata.normalize("NFKC", s or "")
    for ch in "\u200f\u200e\u061c\u200b":
        s = s.replace(ch, "")
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"\\[A-Za-z@]+", "", s)
    s = re.sub(r"^(שאלה|תשובה)\s*[:：]\s*", "", s)
    s = re.sub(r"[\"'׳”’‘־]", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def words(s):
    return {w for w in clean(s).split() if len(w) >= 2}


def first_paragraph(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    paras = re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S)
    for p in paras:
        text = "".join(re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", p, flags=re.S))
        text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
        if text.strip():
            return text
    return ""


doc = fitz.open(os.path.join(WT_RED, "book.pdf"))
lines = []
for pno, page in enumerate(doc):
    for blk in page.get_text("dict")["blocks"]:
        for ln in blk.get("lines", []):
            sp = sorted(ln["spans"], key=lambda s: -s["bbox"][0])  # right-to-left reading order
            lines.append({"page": pno + 1, "y": ln["bbox"][1], "x": ln["bbox"][0], "spans": sp})
lines.sort(key=lambda l: (l["page"], round(l["y"], 1), -l["x"]))

siman_heads = [l for l in lines if l["spans"] and all(s["font"] == "ToraEx2" and round(s["size"], 1) == 14.0 for s in l["spans"])
               and "".join(s["text"] for s in l["spans"]).startswith("סימן")]

blocks, cur, pending = [], None, False
for l in lines:
    sp = l["spans"]
    joined = "".join(s["text"] for s in sp)
    if sp and all(s["font"] == "ToraEx2" and round(s["size"], 1) == 14.0 for s in sp) and joined.startswith("סימן"):
        pending = True  # the next bold block is this siman's question
        continue
    is_q = bool(sp) and all(s["font"] == "ToraEx2" and (s["flags"] & 16) and 11.0 <= round(s["size"], 1) <= 13.0 for s in sp)
    if is_q:
        text = " ".join(s["text"] for s in sp)
        if cur and cur["page"] == l["page"] and l["y"] - cur["y_end"] < 25:
            cur["text"] += " " + text
            cur["y_end"] = l["y"] + 14
        else:
            cur = {"page": l["page"], "text": text, "y_end": l["y"] + 14, "kind": "question" if pending else "bold"}
            blocks.append(cur)
            pending = False
questions = [b for b in blocks if b["kind"] == "question"]

docx_dir = os.path.join(WT_RED, "input_docx")
files = sorted(f for f in os.listdir(docx_dir) if f.lower().endswith(".docx"))
first = {}
for f in files:
    try:
        first[f] = words(first_paragraph(os.path.join(docx_dir, f)))
    except Exception as e:  # noqa
        first[f] = set()
        print("  cannot read", f, type(e).__name__)
proof = json.load(open(os.path.join(WT_MAIN, "proofread-cache.json"), encoding="utf-8"))
q = {f: words(e.get("questionLatex", "")) for f, e in proof.items()}
source_words = {f: q.get(f) or first.get(f) or set() for f in set(q) | set(first)}


def best(qw):
    best_f, best_r = None, 0.0
    for f, t in source_words.items():
        common = len(qw & t)
        if len(t) < 2 or len(qw) < 2 or common < 2:
            continue
        r = common / min(len(qw), len(t))
        if r > best_r:
            best_f, best_r = f, r
    return best_f, round(best_r, 3)


proof_squeezed = {f: re.sub(r"\s+", "", re.sub(r"[\"'׳”’‘־]", "", e.get("questionLatex", ""))) for f, e in proof.items()}


def by_substring(text):
    key = re.sub(r"\s+", "", re.sub(r"[\"'׳”’‘־]", "", clean(text)))
    if len(key) < 10:
        return None
    for f, t in proof_squeezed.items():
        if key in t or t in key:
            return f
    return None


docx_set = set(files)
rows, matched_files = [], {}
for b in questions:
    f, r = best(words(b["text"]))
    how = ""
    if f and r < 0.6:
        f = None
    if f:
        how = "word overlap >= 0.6"
    else:
        f, how = by_substring(b["text"]), "question contained in a proofread-cache question"
    if f:
        matched_files[f] = matched_files.get(f, 0) + 1
    rows.append({"page": b["page"], "question_as_extracted": b["text"], "matched_file": f or "",
                 "matched_by": how, "matched_file_present_as_docx_in_repo": ("yes" if f in docx_set else "no") if f else "",
                 "word_overlap": r})
with open(os.path.join(OUT, "red-pdf-siman-headings.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
n_hit = sum(1 for r in rows if r["matched_file"])
present = sorted(f for f in matched_files if f in docx_set)
absent = sorted(f for f in matched_files if f not in docx_set)
summary = {
    "red_pdf_pages": len(doc), "red_siman_headings": len(siman_heads), "question_blocks_after_heading": len(questions),
    "questions_matched_to_a_source_file": n_hit,
    "distinct_source_files_matched": len(matched_files),
    "source_files_matched_more_than_once": sorted([f for f, c in matched_files.items() if c > 1])[:10],
    "matched_source_files_present_as_docx_in_repo": len(present),
    "matched_source_files_absent_from_repo": len(absent),
    "matched_source_files_only_in_proofread_cache": len([f for f in matched_files if f in q and f not in docx_set]),
    "docx_files_in_repo": len(files),
    "docx_first_paragraph_sample": {f: first_paragraph(os.path.join(docx_dir, f))[:80] for f in files[:3]},
}
with open(os.path.join(OUT, "red-pdf-siman-mapping-summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "red-pdf-simanim-absent-sources.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(absent) + "\n")
print(json.dumps(summary, ensure_ascii=False, indent=1))
print("unmatched:")
for r in [r for r in rows if not r["matched_file"]][:8]:
    print("  p", r["page"], "| overlap", r["word_overlap"], "|", r["question_as_extracted"][:90])
