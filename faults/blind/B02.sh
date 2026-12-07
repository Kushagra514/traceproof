#!/usr/bin/env bash
# recommendationservice memory limit cut to 48Mi (below its working set) with a maxSurge=0 rollout, so it gets OOMKilled
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy recommendationservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}},"template":{"spec":{"containers":[{"name":"server","resources":{"requests":{"memory":"32Mi"},"limits":{"memory":"48Mi"}}}]}}}}'
