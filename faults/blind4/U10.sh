#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# frontend: image tag typo v0.10.77 (does not exist) -> ImagePullBackOff. maxSurge=0/maxUnavailable=1 so the old pod is removed first.
$K patch deploy/frontend -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K set image deploy/frontend server=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/frontend:v0.10.77
