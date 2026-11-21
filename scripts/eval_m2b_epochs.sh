#!/usr/bin/env bash
# Object-aware evaluation of all six M2b-SEP checkpoints (gate v2 primary).
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$HOME/.venvs/he-dapi-eval/bin/python"
OUT="docs/research/m2b"
LOGDIR="logs/m2b_eval"
ROOT="/home/bikash/kaggle_m2b_output/checkpoints/he2dapi_m2b_sep_512"
PRIOR="data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5"
mkdir -p "$OUT" "$LOGDIR"
run() {
  local name="$1" ckpt="$2"
  [ -s "$ckpt" ] || { echo "skip $name (missing $ckpt)"; return 0; }
  if [ -s "$OUT/m2b_${name}_fullprior_val1024.json" ]; then
    echo "skip $name (exists)"; return 0
  fi
  echo "=== $name ==="
  PYTHONPATH=. "$PY" -m src.models.eval_nuclear \
    --mode object \
    --checkpoint "$ckpt" \
    --manifest resources/models/manifest.json \
    --h5 data/processed/hemit_val_registered_1024.h5 \
    --provenance-root data/raw/hemit/extracted \
    --num 630 --sample-stride 10 --patch-size 1024 --ngf 64 \
    --detector stardist --bootstrap 2000 --allow-unmanifested \
    --he-nuclei-h5 "$PRIOR" \
    --out "$OUT/m2b_${name}_fullprior_val1024.json" \
    --per-image-out "$OUT/m2b_${name}_fullprior_val1024_per_image.jsonl" \
    > "$LOGDIR/${name}.log" 2>&1
  echo "done $name"
}
run e1 "$ROOT/checkpoint_epoch1.pt"
run e2 "$ROOT/checkpoint_epoch2.pt"
run e3 "$ROOT/checkpoint_epoch3.pt"
run e4 "$ROOT/checkpoint_epoch4.pt"
run e5 "$ROOT/checkpoint_epoch5.pt"
run e6 "$ROOT/checkpoint_epoch6.pt"
echo "ALL_DONE"
