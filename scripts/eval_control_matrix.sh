#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

PY="${PY:-$HOME/.venvs/he-dapi-eval/bin/python}"
H5="data/processed/hemit_val_registered_1024.h5"
MANIFEST="resources/models/manifest.json"
PROVENANCE="data/raw/hemit/extracted"
OUT_DIR="docs/research/control_matrix"
LOG_DIR="logs/control_matrix"
GATE_RULE="forward gate v2: micro_F1 >= 1.25 * legacy_registered_F1; density_r >= 0.90; count_error <= 0.30; split <= legacy_registered_split; merge <= legacy_registered_merge; mean_p99 <= 80; no blank regression; protocol = registered val1024, StarDist 2D_versatile_fluo, 63 patches, num=630 sample-stride=10"

mkdir -p "$OUT_DIR" "$LOG_DIR"

if [ ! -s "$H5" ]; then
  printf 'FATAL missing registered val H5: %s\n' "$H5" >&2
  exit 2
fi
if [ ! -x "$PY" ]; then
  printf 'FATAL missing eval python: %s\n' "$PY" >&2
  exit 2
fi
if ! "$PY" -c 'import stardist' >/dev/null 2>&1; then
  printf 'FATAL StarDist is not importable in %s\n' "$PY" >&2
  exit 2
fi

GATE_SHA="$(printf '%s' "$GATE_RULE" | sha256sum | cut -d' ' -f1)"
H5_SHA="$(sha256sum "$H5" | cut -d' ' -f1)"
printf '%s\n' "$GATE_SHA" > "$OUT_DIR/gate_v2.sha256"
printf '%s\n' "$GATE_RULE" > "$OUT_DIR/gate_v2.txt"

SUMMARY="$OUT_DIR/SUMMARY.txt"
{
  printf 'M0 control matrix\n'
  printf 'generated_utc %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'h5 %s\n' "$H5"
  printf 'h5_sha256 %s\n' "$H5_SHA"
  printf 'gate_v2_sha256 %s\n' "$GATE_SHA"
  printf 'protocol mode=object detector=stardist_2D_versatile_fluo num=630 sample_stride=10 patch_size=1024 ngf=64 bootstrap=2000\n'
} > "$SUMMARY"

NAMES=(legacy_e200 f1_e12 stage25b_e17)
CHECKPOINTS=(
  "resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt"
  "/home/bikash/kaggle_out_f1/checkpoints/he2dapi_f1_schedule16_512/checkpoint_epoch12.pt"
  "/home/bikash/kaggle_out_stage25b_forward/checkpoints/dapi_quality/checkpoint_best.pt"
)
EXPECTED_SHAS=(
  "6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa"
  "5f416f6472690c5cd5f1433f02c92dc5fcfe3029de28af5fdf27cf86266af6dd"
  "3850b8ba4f6543c3a2e76f125ca5f33164777edc31a6decbe6cee8c300523f72"
)

FAIL=0
for i in "${!NAMES[@]}"; do
  name="${NAMES[$i]}"
  ckpt="${CHECKPOINTS[$i]}"
  expected="${EXPECTED_SHAS[$i]}"
  out="$OUT_DIR/${name}_registered_val1024_stardist.json"
  per_image="$OUT_DIR/${name}_registered_val1024_stardist_per_image.jsonl"
  log="$LOG_DIR/${name}.log"

  if [ ! -s "$ckpt" ]; then
    printf 'SKIP %s: missing checkpoint %s\n' "$name" "$ckpt"
    printf '%s\tSKIP_MISSING_CHECKPOINT\t%s\n' "$name" "$ckpt" >> "$SUMMARY"
    continue
  fi

  actual="$(sha256sum "$ckpt" | cut -d' ' -f1)"
  if [ "$actual" != "$expected" ]; then
    printf 'SKIP %s: SHA-256 mismatch expected %s got %s\n' "$name" "$expected" "$actual"
    printf '%s\tSKIP_SHA256_MISMATCH\t%s\texpected=%s\tactual=%s\n' "$name" "$ckpt" "$expected" "$actual" >> "$SUMMARY"
    FAIL=1
    continue
  fi

  if [ -s "$out" ]; then
    printf 'SKIP %s: immutable result already exists at %s\n' "$name" "$out"
    printf '%s\tSKIP_EXISTING_RESULT\t%s\tsha256=%s\n' "$name" "$out" "$actual" >> "$SUMMARY"
    continue
  fi

  printf 'RUN %s checkpoint=%s sha256=%s\n' "$name" "$ckpt" "$actual"
  if PYTHONPATH=. "$PY" -m src.models.eval_nuclear \
    --mode object \
    --checkpoint "$ckpt" \
    --manifest "$MANIFEST" \
    --h5 "$H5" \
    --provenance-root "$PROVENANCE" \
    --num 630 --sample-stride 10 --patch-size 1024 --ngf 64 \
    --detector stardist --bootstrap 2000 --allow-unmanifested \
    --out "$out" \
    --per-image-out "$per_image" \
    > "$log" 2>&1; then
    printf 'DONE %s result=%s log=%s\n' "$name" "$out" "$log"
    printf '%s\tOK\t%s\tcheckpoint_sha256=%s\n' "$name" "$out" "$actual" >> "$SUMMARY"
  else
    printf 'FAIL %s: see %s\n' "$name" "$log" >&2
    printf '%s\tFAIL\t%s\tcheckpoint_sha256=%s\n' "$name" "$log" "$actual" >> "$SUMMARY"
    FAIL=1
  fi
done

printf 'SUMMARY %s\n' "$SUMMARY"
printf 'RESULTS %s\n' "$OUT_DIR"
printf 'LOGS %s\n' "$LOG_DIR"
exit "$FAIL"
