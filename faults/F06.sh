#!/usr/bin/env bash
# F6 redis-cart scaled to zero
set -euo pipefail
kubectl scale deploy/redis-cart --replicas=0
echo "F06 injected at $(date -u +%H:%M:%SZ)"
