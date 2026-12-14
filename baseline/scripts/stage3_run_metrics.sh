#!/usr/bin/env bash
# Stage 3 — run the per-page measurement on the three PDFs that are compared in stage 3:
# the old book (main), the legacy pipeline run on 218 DOCX files, and the RED book.
# Each run has its own output directory; nothing inside the repository is modified.
set -u
PY=/home/z/.venv/bin/python3
S=/home/z/my-project/scripts/stage3_legacy_metrics.py
W=/home/z/my-project/work
mkdir -p "$W/baseline/stage3"
run() {  # name pdf label
  echo "== $1"
  "$PY" -I "$S" "$2" "$3" "$W/baseline/stage3/$1" > "$W/baseline/stage3/$1.log" 2>&1
  echo "exit $? ; log $W/baseline/stage3/$1.log ($(wc -l < "$W/baseline/stage3/$1.log") lines)"
}
run main   "$W/wt-main/book.pdf"                    legacy-main
run run218 "$W/baseline/run-main-218/book.pdf"      legacy-run218
run red    "$W/wt-red/book.pdf"                     red-book
