#!/usr/bin/env bash
# S3-013 M2c 0-GPU weight-space screen. CPU only, sequential, no Kaggle.
#
# Order (pre-registered): control raw e6 -> primary alpha=0.5 -> descriptive
# blends only if control+primary finishes well inside the 90-min cap.
# Aborts before the primary if the control does not reproduce stored M2b e6.
set -uo pipefail
cd "$(dirname "$0")/../.."

PY="${PYTHON:-$HOME/.venvs/he-dapi-eval/bin/python}"
OUT="${M2C_OUT:-docs/research/m2c}"
BLEND_DIR="$OUT/checkpoints"
LOG_DIR="${M2C_LOG_DIR:-logs/research}"
STAMP="${M2C_STAMP:-$(date -u +%Y%m%dT%H%M%SZ)}"
LOG="$LOG_DIR/m2c_screen_${STAMP}.log"
DESCRIPTIVE_THRESHOLD_S="${M2C_DESCRIPTIVE_THRESHOLD_S:-2400}"  # 40 min
EVAL_TIMEOUT_S="${M2C_EVAL_TIMEOUT_S:-2700}"                    # per-eval guard

mkdir -p "$OUT" "$BLEND_DIR" "$LOG_DIR"
exec > >(tee -a "$LOG") 2>&1

START_EPOCH=$(date +%s)
STARTED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
printf '[M2C] start=%s python=%s out=%s log=%s\n' "$STARTED_AT" "$PY" "$OUT" "$LOG"
printf '[M2C] CPU-only: CUDA_VISIBLE_DEVICES=%s\n' "${CUDA_VISIBLE_DEVICES:-}"

export CUDA_VISIBLE_DEVICES=""
export TF_CPP_MIN_LOG_LEVEL="${TF_CPP_MIN_LOG_LEVEL:-3}"
export PYTHONPATH=.

H5="data/processed/hemit_val_registered_1024.h5"
HE_H5="data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5"
COMMON=(--mode object --h5 "$H5" --num 630 --sample-stride 10
        --patch-size 1024 --ngf 64 --detector stardist --bootstrap 2000
        --allow-unmanifested --he-nuclei-h5 "$HE_H5")

run_eval() {
  local ckpt="$1" out="$2" per="$3" label="$4"
  printf '\n[M2C] eval %s -> %s\n' "$label" "$out"
  timeout "$EVAL_TIMEOUT_S" "$PY" -m src.models.eval_nuclear \
    "${COMMON[@]}" --checkpoint "$ckpt" --per-image-out "$per" --out "$out"
  local rc=$?
  if [[ $rc -ne 0 ]]; then
    printf '[M2C] ERROR %s rc=%s\n' "$label" "$rc"
    return "$rc"
  fi
}

# 1. Create blends (and verify input checkpoint SHAs).
printf '\n[M2C] step 1/3: create weight-space blends\n'
"$PY" scripts/research/make_m2c_screen.py blends --out-dir "$BLEND_DIR" || {
  printf '[M2C] BLOCKER blend creation failed\n'; exit 11; }

E6_CKPT=/home/bikash/kaggle_m2b_output/checkpoints/he2dapi_m2b_sep_512/checkpoint_epoch6.pt
CONTROL="$OUT/screen_e6_control_fullprior_val1024.json"
PRIMARY="$OUT/screen_alpha050_fullprior_val1024.json"

# 2a. Control: raw e6 must reproduce the stored M2b e6 result exactly.
printf '\n[M2C] step 2/3: control raw e6\n'
run_eval "$E6_CKPT" "$CONTROL" \
  "$OUT/screen_e6_control_fullprior_val1024_per_image.jsonl" "control_e6" || {
  printf '[M2C] BLOCKER control eval failed\n'; exit 12; }

if ! "$PY" scripts/research/make_m2c_screen.py check-control \
      --control "$CONTROL" \
      --reference docs/research/m2b/m2b_e6_fullprior_val1024.json \
      --out "$OUT/control_match.json"; then
  printf '\n[M2C] BLOCKER control did not reproduce stored e6 at 1e-9; ABORT screen.\n'
  printf '[M2C] wrote %s\n' "$OUT/control_match.json"
  exit 13
fi
CONTROL_EPOCH=$(date +%s)
printf '[M2C] control+blend wall: %ss\n' "$((CONTROL_EPOCH - START_EPOCH))"

# 2b. Primary: alpha=0.5 (decision-bearing).
printf '\n[M2C] step 3/3: primary alpha=0.5\n'
run_eval "$BLEND_DIR/g_e2e6_a050.pt" "$PRIMARY" \
  "$OUT/screen_alpha050_fullprior_val1024_per_image.jsonl" "primary_a050" || {
  printf '[M2C] BLOCKER primary eval failed\n'; exit 14; }

PRIMARY_EPOCH=$(date +%s)
ELAPSED=$((PRIMARY_EPOCH - START_EPOCH))
printf '[M2C] control+primary wall: %ss (%.2f min)\n' \
  "$ELAPSED" "$(awk "BEGIN{print $ELAPSED/60}")"

# 3. Descriptive blends: only if control+primary is well under the 90-min cap.
DESC_JSONS=()
if (( ELAPSED < DESCRIPTIVE_THRESHOLD_S )); then
  printf '\n[M2C] descriptive blends enabled (elapsed < %ss)\n' "$DESCRIPTIVE_THRESHOLD_S"
  for spec in "a025:g_e2e6_a025.pt" "a075:g_e2e6_a075.pt" "uniform:g_e2_e6_uniform_mean.pt"; do
    name="${spec%%:*}"; file="${spec#*:}"
    out="$OUT/screen_${name}_fullprior_val1024.json"
    if run_eval "$BLEND_DIR/$file" "$out" \
         "$OUT/screen_${name}_fullprior_val1024_per_image.jsonl" "descriptive_${name}"; then
      DESC_JSONS+=("$out")
    else
      printf '[M2C] WARN descriptive %s failed; continuing\n' "$name"
    fi
  done
else
  printf '\n[M2C] descriptive blends SKIPPED: control+primary took %ss >= %ss\n' \
    "$ELAPSED" "$DESCRIPTIVE_THRESHOLD_S"
fi

FINISH_EPOCH=$(date +%s)
FINISHED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
TOTAL=$((FINISH_EPOCH - START_EPOCH))
printf '\n[M2C] total wall: %ss (%.2f min)\n' "$TOTAL" "$(awk "BEGIN{print $TOTAL/60}")"

"$PY" scripts/research/make_m2c_screen.py summarize \
  --control "$CONTROL" \
  --control-match "$OUT/control_match.json" \
  --reference docs/research/m2b/m2b_e6_fullprior_val1024.json \
  --primary "$PRIMARY" \
  --descriptive "${DESC_JSONS[@]}" \
  --blend-dir "$BLEND_DIR" \
  --started-at "$STARTED_AT" \
  --finished-at "$FINISHED_AT" \
  --wall-seconds "$TOTAL" \
  --out "$OUT/screen_result.json" || {
  printf '[M2C] BLOCKER summarize failed\n'; exit 15; }

printf '[M2C] done; result=%s log=%s\n' "$OUT/screen_result.json" "$LOG"
