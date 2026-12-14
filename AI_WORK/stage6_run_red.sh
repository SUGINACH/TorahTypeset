#!/usr/bin/env bash
# Stage 6 harness — run the RED pipeline (node build.js --from-caches) in an
# isolated directory on the simanim of the measured legacy book, then measure
# the resulting PDF with the Stage 3 metrics script.
#
# usage: stage6_run_red.sh <run-name> [overrides.json] [metric-opts...]
#   <run-name>      name of the run; files go to work/stage6/<run-name>/
#   [overrides]     JSON merged into the config ("-" for none)
#   [metric-opts]   passed to stage3_legacy_metrics.py (e.g. --baseline-limit=660)
#
# The repository clone itself is never modified.
set -u
NAME=$1
OVERRIDES=${2:--}
shift; [ $# -gt 0 ] && shift
METRIC_OPTS="$@"
ROOT=/home/z/my-project
S=$ROOT/scripts
W=$ROOT/work
REPO=$W/TorahTypeset
RUN=$W/stage6/$NAME
mkdir -p "$RUN"
rm -rf "$RUN/red-engine" "$RUN/fonts" "$RUN/node_modules" "$RUN/red-renderer.js" "$RUN/build.js" "$RUN/book.pdf" "$RUN/qa-report.json"
cp -r "$REPO/red-engine" "$REPO/fonts" "$REPO/node_modules" "$REPO/red-renderer.js" "$REPO/build.js" "$RUN/"
node "$S/stage6_prepare_run.js" "$W/wt-main" "$REPO/baseline/legacy-book-simanim.csv" "$RUN" "$OVERRIDES" || exit 2
# PATCH="<name> [<name> ...]" applies named experimental patches to the run copy
if [ -n "${PATCH:-}" ]; then
  # shellcheck disable=SC2086
  node "$S/stage6_patch_run.js" "$RUN" $PATCH || exit 4
fi
cd "$RUN"
START=$(date +%s)
node build.js --from-caches > run.log 2>&1
RC=$?
END=$(date +%s)
echo "exit $RC | $((END-START)) s | pages: $(grep -o '[0-9]* עמ' qa-report.json 2>/dev/null | head -1) | log: $RUN/run.log"
tail -4 run.log | cut -c1-200
if [ -s "$RUN/book.pdf" ] && [ -x /home/z/.venv/bin/python3 ]; then
  /home/z/.venv/bin/python3 -I "$S/stage3_legacy_metrics.py" "$RUN/book.pdf" "red-$NAME" "$RUN/metrics" $METRIC_OPTS > "$RUN/metrics.log" 2>&1
  echo "metrics exit $? | $RUN/metrics/"
fi
