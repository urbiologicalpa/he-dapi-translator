#!/usr/bin/env bash
# Tranche B R1 reverse gate: nuclear preservation / saturation / blank /
# hallucination counterfactual for the final (e4) checkpoint of each arm.
# Protocol matches docs/p0_5 (val63/1024, stride 10, counterfactual stride 10).
set -euo pipefail
cd "$(dirname "$0")/.."

PY="$HOME/.venvs/he-dapi-eval/bin/python"
OUT="docs/tranche_b_r1"
LOGDIR="logs/tranche_b_r1_eval"
mkdir -p "$OUT" "$LOGDIR"

run() {
  local arm="$1" ckpt="$2" extra_args=("${@:3}")
  if [ -s "$OUT/reverse_${arm}_e4_val63_1024.json" ]; then
    echo "skip $arm (exists)"
    return 0
  fi
  echo "=== $arm ==="
  PYTHONPATH=. "$PY" -m src.models.eval_nuclear \
    --mode reverse \
    --reverse-checkpoint "$ckpt" \
    --manifest resources/models/manifest.json \
    --h5 data/processed/hemit_val_1024.h5 \
    --provenance-root data/raw/hemit/extracted \
    --num 630 --sample-stride 10 --patch-size 1024 --ngf 64 \
    --reverse-input-detector stardist --he-detector stardist_he \
    --counterfactual-stride 10 --bootstrap 2000 --allow-unmanifested \
    "${extra_args[@]}" \
    --reverse-out "$OUT/reverse_${arm}_e4_val63_1024.json" \
    --reverse-per-image-out "$OUT/reverse_${arm}_e4_val63_1024_per_image.jsonl" \
    > "$LOGDIR/${arm}.log" 2>&1
  echo "done $arm"
}

ROOT="/home/bikash/kaggle_out_r1_reverse/checkpoints"
run control "$ROOT/dapi2he_r1_512_control/checkpoint_epoch4.pt"
run panck "$ROOT/dapi2he_r1_512_panck/checkpoint_epoch4.pt" \
  --source-extra-channels 0
run sham "$ROOT/dapi2he_r1_512_sham/checkpoint_epoch4.pt" \
  --source-extra-channels 0 --source-extra-shift 1
echo "ALL_DONE"
