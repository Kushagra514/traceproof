#!/usr/bin/env bash
# checkoutservice memory request raised to 64Gi (fat-finger Mi->Gi) with a maxSurge=0 rollout, so the new pod cannot be scheduled
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy checkoutservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}},"template":{"spec":{"containers":[{"name":"server","resources":{"requests":{"memory":"64Gi"},"limits":{"memory":"64Gi"}}}]}}}}'
