#!/usr/bin/env bash
# S3-037 / D-A-R: one gated execution, never a resume or scientific retry.
set -uo pipefail

ROOT="/home/bikash/he-dapi-translator"
OUT="$ROOT/docs/research/s4/forward/dar"
RESULT="$OUT/oracle_decode_20261205.json"
SUMS="$OUT/oracle_decode_20261205.SHA256SUMS"
TIME_LOG="$OUT/supervisor_20261205.time"
TIME_SHA="$OUT/supervisor_20261205.time.sha256"
PYTHON="/home/bikash/.venvs/he-dapi-eval/bin/python"
SCRIPT="$ROOT/scripts/research/s4_dar.py"

if [[ "$#" -ne 1 || "$1" != "--execute" ]]; then
    printf 'usage: bash scripts/research/s4_dar.sh --execute\n' >&2
    exit 64
fi
for path in "$RESULT" "$SUMS" "$TIME_LOG" "$TIME_SHA"; do
    if [[ -e "$path" ]]; then
        printf 'D-A-R STOP: refusing overwrite/resume: %s\n' "$path" >&2
        exit 2
    fi
done

cd "$ROOT" || exit 2
bash scripts/crash_guard.sh --preflight || exit $?

export PYTHONPATH=.
export PYTHONDONTWRITEBYTECODE=1
export CUDA_VISIBLE_DEVICES=""
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export TF_NUM_INTRAOP_THREADS=1
export TF_NUM_INTEROP_THREADS=1
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1

/usr/bin/time -v -o "$TIME_LOG" "$PYTHON" "$SCRIPT" --execute
status=$?
if [[ -f "$TIME_LOG" ]]; then
    sha256sum "$TIME_LOG" > "$TIME_SHA.tmp" || exit 2
    mv "$TIME_SHA.tmp" "$TIME_SHA" || exit 2
fi
exit "$status"
