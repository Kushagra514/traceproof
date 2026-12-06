#!/usr/bin/env bash
# F3 currencyservice CPU limit too small -> throttled
set -euo pipefail
kubectl set resources deploy/currencyservice --requests=cpu=5m --limits=cpu=10m
echo "F03 injected at $(date -u +%H:%M:%SZ)"
