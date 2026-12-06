#!/usr/bin/env bash
# F10 adservice image tag does not exist -> stuck rollout (old pod keeps serving)
set -euo pipefail
kubectl set image deploy/adservice server=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/adservice:v0.0.0-bad
echo "F10 injected at $(date -u +%H:%M:%SZ)"
