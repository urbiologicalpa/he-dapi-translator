#!/usr/bin/env bash
# Push the F1 code dataset + Kaggle kernel, then start the low-footprint monitor.
# Fails closed on the host safety gate. Never runs training locally.
set -euo pipefail
cd "$(dirname "$0")/.."
export KAGGLE_API_TOKEN="$(cat "$HOME/.kaggle/api_token")"
CODE="/home/bikash/kaggle_stage/f1/code"
KERNEL="/home/bikash/kaggle_stage/f1/kernel"
NAME="bikasash/he-dapi-code-f1"

bash scripts/crash_guard.sh --preflight || {
  echo "crash_guard BLOCKED: not launching. Free swap/re-run preflight first." >&2
  exit 2
}

if .venv/bin/kaggle datasets status "$NAME" >/dev/null 2>&1; then
  echo "== versioning $NAME =="
  .venv/bin/kaggle datasets version -p "$CODE" \
    -m "F1 schedule16 config/runner $(date -u +%FT%TZ)" -r zip
else
  echo "== creating $NAME =="
  .venv/bin/kaggle datasets create -p "$CODE" -r zip
fi

for _ in $(seq 1 30); do
  st="$(.venv/bin/kaggle datasets status "$NAME" 2>/dev/null | tail -1 || true)"
  echo "dataset status: $st"
  [ "$st" = "ready" ] && break
  sleep 10
done

echo "== pushing kernel =="
.venv/bin/kaggle kernels push -p "$KERNEL"
nohup bash scripts/watch_kaggle_f1.sh >/dev/null 2>&1 &
echo "monitor pid $! (logs/kaggle_f1_monitor.log)"
