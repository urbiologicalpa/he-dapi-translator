#!/usr/bin/env bash
# Resume the H&E nuclei-mask precompute after StarDist/ClipperLib aborts.
# Each abort leaves the last successful index in *.progress; the next run skips
# the offending patch and continues.  One zero mask is preferable to a stuck job.
set -u
cd "$(dirname "$0")/../.."
PROG="data/processed/hemit_train_he_nuclei_512.progress"
START="${1:-0}"
END="${2:-3717}"
while [ "$START" -lt "$END" ]; do
  echo "[RUN] start=$START skip=$START"
  PYTHONPATH=. "$HOME/.venvs/he-dapi-eval/bin/python" \
    scripts/data/make_he_nuclei_masks.py --start "$START" --end "$END" --skip "$START"
  rc=$?
  if [ "$rc" -eq 0 ]; then
    echo "[DONE] $START..$END"
    break
  fi
  last=$(cat "$PROG" 2>/dev/null || echo "$((START-1))")
  next=$((last+1))
  if [ "$next" -le "$START" ]; then
    next=$((START+1))
  fi
  echo "[ABORT] rc=$rc last=$last next=$next"
  START=$next
done
