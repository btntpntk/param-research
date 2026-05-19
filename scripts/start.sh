#!/usr/bin/env bash
# Clean one-shot startup for the Quant Research Platform on a memory-constrained
# Mac (8 GB friendly).
#
# Usage:
#   ./scripts/start.sh           — kills zombies, runs prod backend + prod frontend
#   ./scripts/start.sh dev       — same but uses pnpm dev (only for code edits)
#   ./scripts/start.sh build     — production build only, no start
#   ./scripts/start.sh kill      — kill all platform processes, do nothing else

set -euo pipefail
cd "$(dirname "$0")/.."

MODE="${1:-prod}"

kill_stale() {
  echo "→ killing stale processes by command pattern…"
  pkill -9 -f "next-server"      2>/dev/null || true
  pkill -9 -f "next dev"         2>/dev/null || true
  pkill -9 -f "next start"       2>/dev/null || true
  pkill -9 -f "turbopack"        2>/dev/null || true
  pkill -9 -f "uvicorn"          2>/dev/null || true
  pkill -9 -f "python -m engine" 2>/dev/null || true

  # Catch orphans whose command line is just "Python" — these are children of a
  # dead `uv run` parent and still hold the socket. Kill by port instead.
  for port in 8000 3000; do
    pids=$(lsof -nP -iTCP:"$port" -sTCP:LISTEN -t 2>/dev/null || true)
    if [ -n "$pids" ]; then
      echo "→ killing leftover listener on :$port (pid=$pids)"
      echo "$pids" | xargs kill -9 2>/dev/null || true
    fi
  done

  sleep 2
  echo "→ remaining platform processes:"
  ps -u "$USER" -o pid,command | grep -iE "next|engine|uvicorn|turbopack" | grep -v grep || echo "  (none)"
  echo "→ ports 8000 / 3000:"
  lsof -nP -iTCP:8000 -sTCP:LISTEN 2>/dev/null || echo "  :8000 free"
  lsof -nP -iTCP:3000 -sTCP:LISTEN 2>/dev/null || echo "  :3000 free"
}

case "$MODE" in
  kill)
    kill_stale
    exit 0
    ;;
  build)
    kill_stale
    echo "→ building frontend (prod)…"
    cd web && pnpm build
    echo "→ build complete. Run './scripts/start.sh' to start."
    exit 0
    ;;
  dev)
    kill_stale
    echo "→ starting backend in the background (logs: /tmp/qrp-backend.log)…"
    uv run python -m engine > /tmp/qrp-backend.log 2>&1 &
    BACKEND_PID=$!
    echo "   backend pid=$BACKEND_PID"
    trap "kill $BACKEND_PID 2>/dev/null; pkill -f 'next dev' 2>/dev/null; exit" INT TERM
    echo "→ waiting for backend health…"
    until curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; do sleep 1; done
    echo "   backend ready ✓"
    echo "→ starting frontend dev (Webpack, 3GB heap cap)…"
    cd web && pnpm dev
    ;;
  prod|"")
    if [ ! -d "web/.next" ]; then
      echo "→ no production build found, building first…"
      "$0" build
    fi
    kill_stale
    echo "→ starting backend in the background (logs: /tmp/qrp-backend.log)…"
    uv run python -m engine > /tmp/qrp-backend.log 2>&1 &
    BACKEND_PID=$!
    echo "   backend pid=$BACKEND_PID"
    trap "kill $BACKEND_PID 2>/dev/null; pkill -f 'next start' 2>/dev/null; exit" INT TERM
    echo "→ waiting for backend health…"
    until curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; do sleep 1; done
    echo "   backend ready ✓"
    echo "→ starting frontend in prod mode (light: ~200 MB)…"
    cd web && pnpm start
    ;;
  *)
    echo "Unknown mode: $MODE"
    echo "Usage: $0 [prod|dev|build|kill]"
    exit 1
    ;;
esac
