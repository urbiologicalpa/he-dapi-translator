#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

PY="${PYTHON:-$ROOT/.venv/bin/python}"
PATCH=512
PROB=0.05
WITH_VAL="${WITH_VAL:-1}"
LOG_DIR="logs/registered_he_prior"
mkdir -p "$LOG_DIR"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG="$LOG_DIR/build_${STAMP}.log"

if [[ "${SKIP_PREFLIGHT:-0}" != "1" ]]; then
  set +e
  bash scripts/crash_guard.sh --preflight
  PREFLIGHT=$?
  set -e
  if (( PREFLIGHT != 0 )); then
    echo "[STOP] preflight exit ${PREFLIGHT}; not launching" | tee -a "$LOG"
    exit "$PREFLIGHT"
  fi
fi

build_one() {
  local label="$1" src="$2" out="$3" expected="$4" manifest="$5"
  local progress="${out%.h5}.progress"
  local start=0
  local build=1

  if [[ -f "$out" ]]; then
    if [[ -f "$progress" ]]; then
      local last
      last="$(cat "$progress" 2>/dev/null || true)"
      if [[ "$last" =~ ^[0-9]+$ ]]; then
        start=$((last + 1))
        if (( start >= expected )); then
          build=0
        fi
      fi
    else
      build=0
    fi
  fi

  if (( build == 1 )); then
    echo "[BUILD:${label}] start=${start} $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$LOG"
    PYTHONPATH=. "$PY" -m scripts.data.make_he_nuclei_masks \
      --src "$src" --out "$out" --patch "$PATCH" --prob-thresh "$PROB" \
      --expected-rows "$expected" --manifest-out "$manifest" --start "$start" \
      2>&1 | tee -a "$LOG"
  else
    echo "[BUILD:${label}] skipping; complete output detected" | tee -a "$LOG"
  fi

  "$PY" -c 'import json, sys; d = json.load(open(sys.argv[1])); f = d.get("failed_indices") or []; print(f"[FAILED:{sys.argv[2]}] {f}", flush=True); sys.exit(2 if f else 0)' "$manifest" "$label" | tee -a "$LOG"

  PYTHONPATH=. "$PY" -m scripts.data.make_he_nuclei_masks \
    --src "$src" --out "$out" --patch "$PATCH" --prob-thresh "$PROB" \
    --expected-rows "$expected" --verify-only 2>&1 | tee -a "$LOG"
}

if [[ "$WITH_VAL" == "1" ]]; then
  build_one val \
    data/processed/hemit_val_registered_512.h5 \
    data/processed/hemit_val_registered_he_nuclei_512.h5 \
    630 \
    docs/research/artifacts/hemit_val_registered_he_nuclei_512.manifest.json
fi

build_one train \
  data/processed/hemit_train_registered_512.h5 \
  data/processed/hemit_train_registered_he_nuclei_512.h5 \
  3591 \
  docs/research/artifacts/hemit_train_registered_he_nuclei_512.manifest.json
