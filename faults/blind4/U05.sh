#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# DECOY: productcatalogservice gets EXTRA_LATENCY=3s (debug latency flag left on) -> 120 s later harmless rollout restart of emailservice.
$K set env deploy/productcatalogservice EXTRA_LATENCY=3s
sleep 120
$K rollout restart deploy/emailservice
