#!/usr/bin/env bash
# productcatalogservice gets EXTRA_LATENCY=3s (a debug latency-injection flag left on in prod), so every catalog call is slow
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K set env deploy/productcatalogservice EXTRA_LATENCY=3s
