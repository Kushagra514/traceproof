#!/usr/bin/env bash
# F12 (decoy): restart paymentservice. Harmless; run 2-3 min into F8. Must be ruled out.
set -euo pipefail
kubectl rollout restart deploy/paymentservice
echo "Decoy restart at $(date -u +%H:%M:%S)Z"
