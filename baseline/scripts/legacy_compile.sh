#!/usr/bin/env bash
# Stage 2 helper: recompile a saved legacy book.tex with the user-space LuaLaTeX
# (LuaHBTeX 1.24.0, TeX Live 2026) exactly the way build.js does
# (two runs of: lualatex -interaction=nonstopmode -halt-on-error book.tex).
# Usage: legacy_compile.sh <source-worktree> <dest-workdir>
set -u
SRC="$1"; DEST="$2"
BIN=/home/z/my-project/work/texdist/TinyTeX/bin/x86_64-linux
chmod -R u+w "$DEST" 2>/dev/null
rm -rf "$DEST"; mkdir -p "$DEST"
cp "$SRC/book.tex" "$DEST/book.tex"
cp -r "$SRC/fonts" "$DEST/fonts"
chmod -R u+w "$DEST/fonts"
cd "$DEST" || exit 1
sha256sum book.tex > book.tex.sha256
for run in 1 2; do
  echo "=== lualatex run $run ==="
  "$BIN/lualatex" -interaction=nonstopmode -halt-on-error book.tex > "lualatex-run${run}.console.log" 2>&1
  echo "exit=$?"
  cp book.log "book.run${run}.log" 2>/dev/null
  [ -f book.aux ] && cp book.aux "book.run${run}.aux"
done
pdfinfo book.pdf | grep -E 'Pages|Page size|Producer'
tail -5 "lualatex-run2.console.log"
