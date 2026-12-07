#!/usr/bin/env bash
set -euo pipefail

export PYTHONPATH=/app/backend
export AUTOHOST_DATA_DIR="${AUTOHOST_DATA_DIR:-/app/data}"
export AUTOHOST_HOST="127.0.0.1"
export AUTOHOST_PORT="8001"
export AUTOHOST_INTERNAL_API_URL="http://127.0.0.1:8001"

mkdir -p "$AUTOHOST_DATA_DIR"

# Start AutoHost FastAPI backend on internal port 8001
uvicorn autohost.fastapi_app:app --host 127.0.0.1 --port 8001 &
BACKEND_PID=$!

cleanup() {
  kill "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Wait briefly for backend readiness before starting Next.js proxy
for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8001/api/health >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

export HOSTNAME="0.0.0.0"
export PORT="${PORT:-3000}"
export NODE_ENV="production"

cd /app/frontend
exec node server.js
