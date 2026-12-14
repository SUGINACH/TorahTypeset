#!/usr/bin/env bash
# Stage 2 — copy the baseline evidence into the repository's baseline/ directory
# (working tree of 2.0.0RED). Working copies, node_modules, DOCX copies and the
# large content-model dumps stay outside git; their hashes are recorded instead.
#
# Usage: stage2_collect.sh <repo-baseline-dir>
set -euo pipefail
SRC=/home/z/my-project/work/baseline
DEST="$1"
mkdir -p "$DEST/main/book-recompiled" "$DEST/main/legacy-pipeline-8" "$DEST/main/legacy-pipeline-218" "$DEST/branch-2/pipeline-8"
cp "$SRC/main-recompile/book.pdf" "$SRC/validation/recompile-validation.json" "$SRC/validation/recompile-validation.md" "$DEST/main/book-recompiled/"
cp "$SRC/main-recompile/book.run1.log" "$SRC/main-recompile/book.run2.log" "$DEST/main/book-recompiled/" 2>/dev/null || true
for pair in "run-main-small:legacy-pipeline-8" "run-main-218:legacy-pipeline-218"; do
  s=${pair%%:*}; d=${pair##*:}
  for f in book.pdf book.tex qa-report.json run.console.log run-verification.json build.js.baseline-harness.patch \
           tool-versions.txt npm-ci.log book.log; do
    [ -e "$SRC/$s/$f" ] && cp "$SRC/$s/$f" "$DEST/main/$d/"
  done
done
for f in book.pdf book.tex run.console.log run-verification.json build.js.baseline-harness.patch tool-versions.txt npm-ci.log book.log; do
  [ -e "$SRC/run-2-small/$f" ] && cp "$SRC/run-2-small/$f" "$DEST/branch-2/pipeline-8/"
done
for f in font-manifest.csv pdf-fonts.csv red-pdf-embedded-fonts.csv font-config-keys.json source-manifest.csv \
         source-manifest-summary.json legacy-book-simanim.csv red-pdf-siman-headings.csv \
         red-pdf-siman-mapping-summary.json red-pdf-simanim-absent-sources.txt corpus-218.txt subset-small.txt; do
  cp "$SRC/$f" "$DEST/"
done
( cd "$SRC" && sha256sum run-main-small/content-model.json run-main-218/content-model.json run-2-small/content-model.json \
    main-recompile/book.tex run-main-218/book.tex run-main-small/book.tex run-2-small/book.tex ) > "$DEST/sha256-large-artifacts.txt"
mkdir -p "$DEST/scripts"
cp /home/z/my-project/scripts/stage2_*.py /home/z/my-project/scripts/stage2_*.sh /home/z/my-project/scripts/blank_api_key.js \
   /home/z/my-project/scripts/legacy_compile.sh /home/z/my-project/scripts/pdf_page_lines.py "$DEST/scripts/"
# refuse to deliver anything that looks like an API key
if grep -rIl "AI""za" "$DEST"; then echo "secret-like string found — nothing delivered" >&2; exit 9; fi
echo "collected into $DEST"
find "$DEST" -type f | wc -l
