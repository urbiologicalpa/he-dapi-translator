#!/usr/bin/env bash
# Poll the M2b-SEP kernel until it leaves RUNNING/QUEUED; small footprint.
set -u
cd "$(dirname "$0")/.."
KERNEL="bikasash/he-dapi-m2c-count-512"
LOG="logs/kaggle_m2c_monitor.log"
OUT="/home/bikash/kaggle_m2c_output"
export KAGGLE_API_TOKEN="$(cat "$HOME/.kaggle/api_token")"
echo "[$(date -u +%FT%TZ)] monitor start pid=$$ kernel=$KERNEL" >> "$LOG"
while true; do
  status="$(.venv/bin/kaggle kernels status "$KERNEL" 2>/dev/null | tail -1)"
  echo "[$(date -u +%FT%TZ)] $status" >> "$LOG"
  if ! echo "$status" | grep -qE 'RUNNING|QUEUED'; then
    timeout 90 .venv/bin/kaggle kernels logs -f "$KERNEL" 2>/dev/null \
      | grep -E '\[Epoch|\[VAL\]|\[DONE\]|FATAL|Error|Traceback' \
      | tail -80 >> "$LOG"
    if echo "$status" | grep -q 'COMPLETE'; then
      echo "[$(date -u +%FT%TZ)] pulling output" >> "$LOG"
      if bash scripts/crash_guard.sh --preflight >> "$LOG" 2>&1; then
        .venv/bin/kaggle kernels output "$KERNEL" -p "$OUT" \
          >> "$LOG" 2>&1 || echo "[$(date -u +%FT%TZ)] PULL FAILED" >> "$LOG"
        find "$OUT/checkpoints/he2dapi_m2c_count_512" -maxdepth 1 \
          -name 'checkpoint_epoch*.pt' -printf '%f %s\n' 2>/dev/null \
          | sort -V >> "$LOG"
      else
        echo "[$(date -u +%FT%TZ)] PULL BLOCKED by preflight" >> "$LOG"
      fi
    fi
    echo "[$(date -u +%FT%TZ)] monitor end" >> "$LOG"
    exit 0
  fi
  sleep 180
done
