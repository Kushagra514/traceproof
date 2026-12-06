#!/usr/bin/env bash
# F4 paymentservice scaled to zero
set -euo pipefail
kubectl scale deploy/paymentservice --replicas=0
echo "F04 injected at $(date -u +%H:%M:%SZ)"
