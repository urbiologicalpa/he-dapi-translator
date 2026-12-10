#!/usr/bin/env bash
# S3-042/R3A: one fixed cached audit; no resume, model load, or inference.
set -euo pipefail
if [[ "$#" -ne 1 || "$1" != "--execute" ]]; then
  printf 'usage: bash scripts/research/s4_r3a.sh --execute\n' >&2
  exit 64
fi
ROOT="/home/bikash/he-dapi-translator"
cd "$ROOT"
RUNNER="scripts/research/s4_r3a.py"
EXPECTED_RUNNER_SHA="0739f8dcb5e1dacdaa3d0d7f76667fc5c4ed762035029a6a91c12315cb45d457"
if [[ "$(sha256sum "$RUNNER" | cut -d' ' -f1)" != "$EXPECTED_RUNNER_SHA" ]]; then
  printf 'R3A runner SHA mismatch\n' >&2
  exit 65
fi
OUT="docs/research/s4/reverse/r3a"
DATE="20261208"
protected=(
  "$OUT/r3a_${DATE}.json" "$OUT/r3a_${DATE}_per_image.jsonl"
  "$OUT/run_manifest_${DATE}.json" "$OUT/r3a_${DATE}.SHA256SUMS"
  "$OUT/execution_${DATE}.log" "$OUT/supervisor_${DATE}.time"
  "$OUT/execution_${DATE}.log.sha256" "$OUT/supervisor_${DATE}.time.sha256"
)
for path in "${protected[@]}"; do
  if [[ -e "$path" || -e "${path}.tmp" ]]; then
    printf 'R3A output exists; resume/retry refused: %s\n' "$path" >&2
    exit 66
  fi
done
bash scripts/crash_guard.sh --preflight
set +e
/usr/bin/time -v -o "$OUT/supervisor_${DATE}.time" \
  timeout --signal=TERM --kill-after=15s 30m \
  env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 PYTHONPATH=. \
      CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
      OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
      .venv/bin/python scripts/research/s4_r3a.py --execute \
      > "$OUT/execution_${DATE}.log" 2>&1
status=$?
set -e
sha256sum "$OUT/execution_${DATE}.log" > "$OUT/execution_${DATE}.log.sha256"
if [[ -f "$OUT/supervisor_${DATE}.time" ]]; then
  sha256sum "$OUT/supervisor_${DATE}.time" > "$OUT/supervisor_${DATE}.time.sha256"
fi
exit "$status"
