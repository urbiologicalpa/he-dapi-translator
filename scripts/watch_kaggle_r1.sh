#!/usr/bin/env bash
# Poll the Tranche B R1 reverse kernel until it leaves RUNNING/QUEUED.
# Small footprint: one Kaggle status/log call every 5 minutes.
set -u
cd "$(dirname "$0")/.."
KERNEL="bikasash/he-dapi-tranche-b-r1-reverse-512"
LOG="logs/kaggle_r1_monitor.log"
export KAGGLE_API_TOKEN="$(cat "$HOME/.kaggle/api_token")"
echo "[$(date -u +%FT%TZ)] monitor start pid=$$ kernel=$KERNEL" >> "$LOG"
while true; do
  status="$(.venv/bin/kaggle kernels status "$KERNEL" 2>/dev/null | tail -1)"
  echo "[$(date -u +%FT%TZ)] $status" >> "$LOG"
  if ! echo "$status" | grep -qE 'RUNNING|QUEUED'; then
    .venv/bin/kaggle kernels logs "$KERNEL" 2>/dev/null \
      | grep -E '\[Epoch|\[VAL\]|\[DONE\]|ALL_ARMS_DONE|FATAL|Error|Traceback' \
      | tail -60 >> "$LOG"
    echo "[$(date -u +%FT%TZ)] monitor end" >> "$LOG"
    exit 0
  fi
  sleep 300
done
