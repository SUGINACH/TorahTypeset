#!/usr/bin/env bash
# Stage 2 — run the legacy Node pipeline (branch `main` or `2`) in a separate,
# writable working copy, with the frozen caches and without any AI call.
#
# Usage: stage2_run_legacy.sh <main|2> <corpus-list-file> <dest-dir>
set -euo pipefail
BRANCH="$1"; LIST="$2"; DEST="$3"
WORK=/home/z/my-project/work
case "$BRANCH" in
  main) SRC="$WORK/wt-main" ;;
  2)    SRC="$WORK/wt-2" ;;
  *) echo "branch must be main or 2" >&2; exit 2 ;;
esac
TEXBIN="$WORK/texdist/TinyTeX/bin/x86_64-linux"
if [ -e "$DEST" ]; then echo "dest already exists: $DEST" >&2; exit 3; fi
mkdir -p "$DEST/input_docx"
for f in build.js package.json package-lock.json config.json config.personal.bak.json \
         book-plan.json proofread-cache.json section-notes-cache.json style-profiles.json \
         index.html ui-server.js 1.png README.md; do
  [ -e "$SRC/$f" ] && cp "$SRC/$f" "$DEST/$f"
done
cp -r "$SRC/node_modules" "$DEST/node_modules"
cp -r "$SRC/fonts" "$DEST/fonts"
chmod -R u+w "$DEST"
# The node_modules committed in `main` is incomplete (fast-xml-parser lacks
# src/xmlparser, strnum is absent). Keep it for provenance and install the
# versions pinned by the branch's own package-lock.json.
mv "$DEST/node_modules" "$DEST/node_modules.committed"
( cd "$DEST" && npm ci --omit=dev --no-audit --no-fund > npm-ci.log 2>&1 ) || { echo "npm ci failed" >&2; tail -5 "$DEST/npm-ci.log"; exit 4; }
echo "npm ci: $(ls "$DEST/node_modules" | tr '\n' ' ')"
n=0
while IFS= read -r name; do
  [ -n "$name" ] && cp "$WORK/wt-red/input_docx/$name" "$DEST/input_docx/" && n=$((n+1))
done < "$LIST"
echo "docx copied: $n"
node /home/z/my-project/scripts/blank_api_key.js "$DEST/config.json" "$DEST/config.personal.bak.json"
/home/z/.venv/bin/python3 -I /home/z/my-project/scripts/stage2_harness_patch.py "$DEST/build.js"
{ echo "node: $(node --version)"; echo "lualatex: $("$TEXBIN/lualatex" --version | head -1)"; echo "uname: $(uname -s -r -m)"; } > "$DEST/tool-versions.txt"
rc=0
( cd "$DEST" && env -u GEMINI_API_KEY TT_FORCE_CACHE=1 TT_DUMP_MODEL="$DEST/content-model.json" PATH="$TEXBIN:$PATH" node build.js > run.console.log 2>&1 ) || rc=$?
echo "exit code: $rc"
tail -n 20 "$DEST/run.console.log"
ls -la "$DEST"/book.tex "$DEST"/book.pdf "$DEST"/qa-report.json "$DEST"/content-model.json 2>&1 || true
