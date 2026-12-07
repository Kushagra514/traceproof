#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# frontend: livenessProbe httpGet port changed 8080 -> 8081 (nothing listens) -> kubelet restarts the container repeatedly.
$K patch deploy/frontend -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","livenessProbe":{"httpGet":{"port":8081}}}]}}}}'
