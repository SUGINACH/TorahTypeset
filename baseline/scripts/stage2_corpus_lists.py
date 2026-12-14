#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2 — define the baseline corpora from baseline/source-manifest.csv.

  corpus-218  : every DOCX in the repository that has both a book-plan entry
                and a proofread-cache entry (exact file name)
  subset-small: the hakdama + the two simanim that also exist in the old book
                + the first two files of four different (part, halacha) groups

Writes <out>/corpus-218.txt and <out>/subset-small.txt (one file name per line).

Usage: stage2_corpus_lists.py <baseline-dir>
"""
import csv
import os
import sys

BASE = sys.argv[1]
with open(os.path.join(BASE, "source-manifest.csv"), encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
corpus = [r for r in rows if r["in_book_plan"] == "yes" and r["in_proofread_cache"] == "yes"]
corpus.sort(key=lambda r: r["file"])
with open(os.path.join(BASE, "corpus-218.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(r["file"] for r in corpus) + "\n")

small = [r for r in rows if r["plan_docType"] != "shut" and r["plan_docType"]]
legacy_present = {"חתימה על פינוי בינוי.docx", "סוכן טיסות שהתבטלה הטיסה עקב המלחמה.docx"}
small += [r for r in corpus if r["file"] in legacy_present]
groups = {}
for r in corpus:
    groups.setdefault((r["plan_part"], r["plan_halacha"]), []).append(r["file"])
for key in sorted(groups)[:4]:
    for name in groups[key][:2]:
        if name not in [r["file"] for r in small]:
            small.append(corpus[[r["file"] for r in corpus].index(name)])
names = []
for r in small:
    if r["file"] not in names:
        names.append(r["file"])
with open(os.path.join(BASE, "subset-small.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(names) + "\n")
print("corpus-218:", len(corpus), "| subset-small:", len(names))
for n in names:
    print("  ", n)
