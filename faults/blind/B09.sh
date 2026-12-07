#!/usr/bin/env bash
# frontend CHECKOUT_SERVICE_ADDR points to a non-existent service name checkout:5050 (rename never happened)
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K set env deploy/frontend CHECKOUT_SERVICE_ADDR=checkout:5050
