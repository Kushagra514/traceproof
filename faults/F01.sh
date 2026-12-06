#!/usr/bin/env bash
# F1 cartservice memory limit too small -> OOMKilled
set -euo pipefail
kubectl set resources deploy/cartservice --requests=memory=16Mi --limits=memory=32Mi
echo "F01 injected at $(date -u +%H:%M:%SZ)"
