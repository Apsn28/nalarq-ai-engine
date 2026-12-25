#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
port="${NALARQ_PORT:-8000}"
host="${NALARQ_HOST:-127.0.0.1}"
while (($#)); do
  case "$1" in
    --port) port="$2"; shift 2 ;;
    --host) host="$2"; shift 2 ;;
    --strictPort) shift ;;
    *) printf 'Argumen tidak dikenal: %s\n' "$1" >&2; exit 2 ;;
  esac
done
export NALARQ_ORIGINS="${NALARQ_ORIGINS:-http://127.0.0.1:$port,http://localhost:$port,http://127.0.0.1:5173,http://localhost:5173}"
exec "${NALARQ_PYTHON:-.venv/bin/python}" -m uvicorn app.main:app --host "$host" --port "$port"
