#!/usr/bin/env bash
# F8: cartservice points at a Redis host that does not exist (typo: redis-cartt).
# Pods stay Running; the frontend returns HTTP 500. Undo with faults/reset.sh
set -euo pipefail
kubectl set env deploy/cartservice REDIS_ADDR=redis-cartt:6379
echo "F8 injected at $(date -u +%H:%M:%S)Z. Frontend errors start in ~10-30 s."
