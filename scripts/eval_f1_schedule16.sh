#!/usr/bin/env bash
# Object-aware eval of F1 forward checkpoints on val63/1024.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$HOME/.venvs/he-dapi-eval/bin/python"
OUT="docs/f1_schedule16"
LOGDIR="logs/f1_schedule16_eval"
mkdir -p "$OUT" "$LOGDIR"
ROOT="/home/bikash/kaggle_out_f1/checkpoints/he2dapi_f1_schedule16_512"
run() {
  local name="$1" ckpt="$2"
  [ -s "$ckpt" ] || { echo "skip $name (missing $ckpt)"; return 0; }
  if [ -s "$OUT/forward_${name}_val63_1024.json" ]; then
    echo "skip $name (exists)"; return 0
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
run e1 "$ROOT/checkpoint_epoch1.pt"
run e2 "$ROOT/checkpoint_epoch2.pt"
run e4 "$ROOT/checkpoint_epoch4.pt"
run e8 "$ROOT/checkpoint_epoch8.pt"
run e12 "$ROOT/checkpoint_epoch12.pt"
run e16 "$ROOT/checkpoint_epoch16.pt"
echo "ALL_DONE"
