#!/usr/bin/env bash
# checkoutservice scaled to 0 replicas (cost-cutting script hit the wrong deployment)
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K scale deploy/checkoutservice --replicas=0
