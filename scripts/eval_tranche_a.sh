#!/usr/bin/env bash
# Evaluate Tranche A generators on the common val63/1024 StarDist object protocol.
# Idempotent: skips candidates whose JSON output already exists.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="$HOME/.venvs/he-dapi-eval/bin/python"
OUT="docs/tranche_a"
LOGDIR="logs/tranche_a_eval"
mkdir -p "$OUT" "$LOGDIR"

run() {
  local name="$1" ckpt="$2"
  if [ -s "$OUT/forward_${name}_val63_1024.json" ]; then
    echo "skip $name (exists)"
    return 0
  fi
  echo "=== $name ==="
  PYTHONPATH=. "$PY" -m src.models.eval_nuclear \
    --mode object \
    --checkpoint "$ckpt" \
    --manifest resources/models/manifest.json \
    --h5 data/processed/hemit_val_1024.h5 \
    --provenance-root data/raw/hemit/extracted \
    --num 630 --sample-stride 10 --patch-size 1024 --ngf 64 \
    --detector stardist --bootstrap 2000 --allow-unmanifested \
    --out "$OUT/forward_${name}_val63_1024.json" \
    --per-image-out "$OUT/forward_${name}_val63_1024_per_image.jsonl" \
    > "$LOGDIR/${name}.log" 2>&1
  echo "done $name"
}

ROOT="/home/bikash/kaggle_out_tranche_a/checkpoints"
run legacy resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt
run control_best "$ROOT/he2dapi_control_512/generator_best.pt"
run control_last "$ROOT/he2dapi_control_512/generator_last.pt"
run instance_best "$ROOT/he2dapi_instance_512/generator_best.pt"
run instance_last "$ROOT/he2dapi_instance_512/generator_last.pt"
echo "ALL_DONE"
