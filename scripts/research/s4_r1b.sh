#!/usr/bin/env bash
# S3-038/R1-B: fresh-owner-approval required; no resume or altered retry.
set -euo pipefail
if [[ "$#" -ne 1 || "$1" != "--execute" ]]; then
  printf 'usage: bash scripts/research/s4_r1b.sh --execute\n' >&2
  exit 64
fi
ROOT="/home/bikash/he-dapi-translator"
cd "$ROOT"
RUNNER="scripts/research/s4_r1b.py"
EXPECTED_RUNNER_SHA="1eeea8a122abaead76adf861aed7ebab63aa5dbe48d085a1d08943d10e6f7f9b"
SCIENCE_RUNNER="scripts/research/s4_r1.py"
EXPECTED_SCIENCE_SHA="aeef02febaa93a8bdd53e4ad270878eb2c011a7f24c71bdc520f17d16c033715"
if [[ "$(sha256sum "$RUNNER" | cut -d' ' -f1)" != "$EXPECTED_RUNNER_SHA" ]]; then
  printf 'R1-B runner SHA mismatch\n' >&2
  exit 65
fi
if [[ "$(sha256sum "$SCIENCE_RUNNER" | cut -d' ' -f1)" != "$EXPECTED_SCIENCE_SHA" ]]; then
  printf 'R1 frozen scientific runner SHA mismatch\n' >&2
  exit 65
fi
OUT="docs/research/s4/reverse/r1b"
DATE="20261207"
protected=(
  "$OUT/r1b_${DATE}.json" "$OUT/identity_${DATE}.json"
  "$OUT/features_${DATE}.npz" "$OUT/r1b_${DATE}_per_image.jsonl"
  "$OUT/run_manifest_${DATE}.json" "$OUT/r1b_${DATE}.SHA256SUMS"
  "$OUT/predictions_${DATE}" "$OUT/work_${DATE}"
  "$OUT/execution_${DATE}.log" "$OUT/supervisor_${DATE}.time"
  "$OUT/execution_${DATE}.log.sha256" "$OUT/supervisor_${DATE}.time.sha256"
)
for phase in identity predict fid lpips; do
  protected+=("$OUT/${phase}_${DATE}.json" "$OUT/${phase}_${DATE}.log" "$OUT/${phase}_${DATE}.time")
done
for path in "${protected[@]}"; do
  if [[ -e "$path" ]]; then
    printf 'R1-B output exists; resume/retry refused: %s\n' "$path" >&2
    exit 66
  fi
done
if compgen -G "$OUT/*.tmp" >/dev/null; then
  printf 'R1-B output exists; resume/retry refused\n' >&2
  exit 66
fi
bash scripts/crash_guard.sh --preflight
set +e
/usr/bin/time -v -o "$OUT/supervisor_${DATE}.time" \
  timeout --signal=TERM --kill-after=30s 12h \
  env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 \
      PYTHONPATH=.:packages/he-dapi/src CUDA_VISIBLE_DEVICES="" \
      HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TORCH_HOME=/home/bikash/.cache/torch \
      OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
      .venv/bin/python scripts/research/s4_r1b.py --execute \
      > "$OUT/execution_${DATE}.log" 2>&1
status=$?
set -e
sha256sum "$OUT/execution_${DATE}.log" > "$OUT/execution_${DATE}.log.sha256"
if [[ -f "$OUT/supervisor_${DATE}.time" ]]; then
  sha256sum "$OUT/supervisor_${DATE}.time" > "$OUT/supervisor_${DATE}.time.sha256"
fi
exit "$status"
