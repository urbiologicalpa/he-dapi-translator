#!/usr/bin/env bash
# Object-aware eval of the A2b (he_nuclei_weight 20) H&E-prior distillation
# per-epoch checkpoints on val63/1024. Pixel val selection is not the gate.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="$HOME/.venvs/he-dapi-eval/bin/python"
OUT="docs/heprior20"
LOGDIR="logs/heprior20_eval"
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

ROOT="/home/bikash/kaggle_out_heprior20/checkpoints/he2dapi_heprior20_512"
run e1 "$ROOT/checkpoint_epoch1.pt"
run e2 "$ROOT/checkpoint_epoch2.pt"
run e3 "$ROOT/checkpoint_epoch3.pt"
run e4 "$ROOT/checkpoint_epoch4.pt"
echo "ALL_DONE"
