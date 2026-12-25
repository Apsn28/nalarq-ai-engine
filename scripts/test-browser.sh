#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python_bin="${NALARQ_PYTHON:-.venv/bin/python}"
port="${NALARQ_TEST_PORT:-8118}"
test_dir="$(mktemp -d)"
chmod 700 "$test_dir"
app_pid=
cleanup() {
  if [[ -n "$app_pid" ]]; then
    kill "$app_pid" 2>/dev/null || true
    wait "$app_pid" 2>/dev/null || true
  fi
  rm -rf "$test_dir"
}
trap cleanup EXIT
export NALARQ_DATABASE_URL="sqlite:///$test_dir/nalarq.sqlite3"
export NALARQ_TEST_CREDENTIALS="$test_dir/accounts.tsv"
export NALARQ_E2E_URL="http://127.0.0.1:$port"
export NALARQ_ORIGINS="$NALARQ_E2E_URL"
export NALARQ_SECURE_COOKIE=0
export OPENBLAS_NUM_THREADS=1
"$python_bin" -m alembic upgrade head
"$python_bin" -m app.demo > "$NALARQ_TEST_CREDENTIALS"
"$python_bin" -m uvicorn app.main:app --host 127.0.0.1 --port "$port" > "$test_dir/server.log" 2>&1 &
app_pid=$!
for attempt in $(seq 1 50); do
  if curl -fsS "$NALARQ_E2E_URL/api/health" > /dev/null 2>&1; then
    (cd frontend && ./node_modules/.bin/playwright test "$@") || { cat "$test_dir/server.log"; exit 1; }
    exit 0
  fi
  sleep .2
done
cat "$test_dir/server.log"
exit 1
