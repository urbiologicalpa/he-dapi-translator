#!/usr/bin/env bash
# Poll the Tranche A3 prior+instance kernel until it leaves RUNNING/QUEUED.
# Small footprint: one Kaggle status/log call every 3 minutes.
set -u
cd "$(dirname "$0")/.."
KERNEL="bikasash/he-dapi-tranche-a3-prior-instance-512"
LOG="logs/kaggle_a3_monitor.log"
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
  sleep 180
done
