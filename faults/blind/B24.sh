#!/usr/bin/env bash
# DECOY: productcatalogservice CPU limit cut to 5m (throttled, slow); 120 s later frontend is harmlessly scaled to 2 replicas
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy productcatalogservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","resources":{"requests":{"cpu":"5m"},"limits":{"cpu":"5m"}}}]}}}}'
sleep 120
$K scale deploy/frontend --replicas=2
