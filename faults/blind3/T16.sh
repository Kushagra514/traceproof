#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Node maintenance: the only node is cordoned and the redis-cart pod is evicted/deleted; replacement cannot be scheduled.
kubectl --context kind-traceproof cordon traceproof-control-plane
$K delete pod -l app=redis-cart --wait=false
