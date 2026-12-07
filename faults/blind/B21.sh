#!/usr/bin/env bash
# NO EFFECT: paymentservice memory limit raised 128Mi->256Mi and request 64Mi->96Mi, triggering a normal rollout
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy paymentservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","resources":{"requests":{"memory":"96Mi"},"limits":{"memory":"256Mi"}}}]}}}}'
