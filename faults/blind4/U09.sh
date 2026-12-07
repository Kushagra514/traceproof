#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# node maintenance: the only node is cordoned, then the currencyservice pod is evicted/deleted -> replacement cannot schedule (Pending).
kubectl --context kind-traceproof cordon traceproof-control-plane
$K delete pod -l app=currencyservice --wait=false
