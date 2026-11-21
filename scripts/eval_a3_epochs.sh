#!/usr/bin/env bash
# Object-aware eval of Tranche A3 per-epoch checkpoints on val63/1024.
# Pixel val selection is not the gate.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="$HOME/.venvs/he-dapi-eval/bin/python"
OUT="docs/tranche_a3"
LOGDIR="logs/tranche_a3_eval"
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

ROOT="/home/bikash/kaggle_out_a3/checkpoints"
run prior20_e1 "$ROOT/he2dapi_prior_instance20_512/checkpoint_epoch1.pt"
run prior20_e2 "$ROOT/he2dapi_prior_instance20_512/checkpoint_epoch2.pt"
run prior20_e3 "$ROOT/he2dapi_prior_instance20_512/checkpoint_epoch3.pt"
run prior20_e4 "$ROOT/he2dapi_prior_instance20_512/checkpoint_epoch4.pt"
run prior10_e1 "$ROOT/he2dapi_prior_instance10_512/checkpoint_epoch1.pt"
run prior10_e2 "$ROOT/he2dapi_prior_instance10_512/checkpoint_epoch2.pt"
run prior10_e3 "$ROOT/he2dapi_prior_instance10_512/checkpoint_epoch3.pt"
run prior10_e4 "$ROOT/he2dapi_prior_instance10_512/checkpoint_epoch4.pt"
echo "ALL_DONE"
