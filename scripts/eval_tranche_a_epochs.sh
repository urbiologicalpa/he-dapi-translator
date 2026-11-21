#!/usr/bin/env bash
# Object-aware re-rank of Tranche A per-epoch checkpoints on val63/1024.
# The trainer selected checkpoints by pixel score only; this checks whether an
# earlier epoch has better nucleus-instance utility.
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
run control_e1 "$ROOT/he2dapi_control_512/checkpoint_epoch1.pt"
run control_e2 "$ROOT/he2dapi_control_512/checkpoint_epoch2.pt"
run instance_e1 "$ROOT/he2dapi_instance_512/checkpoint_epoch1.pt"
run instance_e2 "$ROOT/he2dapi_instance_512/checkpoint_epoch2.pt"
run instance_e3 "$ROOT/he2dapi_instance_512/checkpoint_epoch3.pt"
echo "ALL_DONE"
