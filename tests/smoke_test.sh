#!/usr/bin/env bash
set -e
echo "Starting smoke test..."
# ensure db reset
rm -f queuectl.db || true

# enqueue jobs: one will succeed, one will fail and go to DLQ
python -m queuectl.cli enqueue '{"id":"ok","command":"echo ok; exit 0","max_retries":2}'
python -m queuectl.cli enqueue '{"id":"bad","command":"bash -c \"exit 2\"","max_retries":2}'

# run a worker in background
python -m queuectl.cli worker start --count 1 &
WPID=$!
sleep 6
kill -INT $WPID || true
wait $WPID || true

echo "Jobs after run:"
python -m queuectl.cli list

echo "DLQ:"
python -m queuectl.cli dlq list
