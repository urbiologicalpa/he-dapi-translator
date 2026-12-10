#!/usr/bin/env bash
# S3-011 M4 data audit: CPU-only, reproducible, resumable.
# Uses the eval venv because label-noise imports StarDist/TensorFlow.
set -euo pipefail
cd "$(dirname "$0")/../.."

PY="${PYTHON:-$HOME/.venvs/he-dapi-eval/bin/python}"
OUT="${M4_OUT:-docs/research/m4}"
LOG_DIR="${M4_LOG_DIR:-logs/research}"
STAMP="${M4_STAMP:-$(date -u +%Y%m%dT%H%M%SZ)}"
LOG="$LOG_DIR/m4_audit_${STAMP}.log"

mkdir -p "$OUT" "$LOG_DIR"
printf '[M4] python=%s out=%s log=%s\n' "$PY" "$OUT" "$LOG"

TF_CPP_MIN_LOG_LEVEL="${TF_CPP_MIN_LOG_LEVEL:-3}" \
CUDA_VISIBLE_DEVICES="" \
PYTHONPATH=. "$PY" scripts/research/audit_m4_data.py \
  --out-dir "$OUT" "$@" 2>&1 | tee "$LOG"

printf '[M4] done; log=%s\n' "$LOG"
