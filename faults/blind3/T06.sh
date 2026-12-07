#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Typo in checkoutservice SHIPPING_SERVICE_ADDR port (5051 instead of 50051); default rolling update.
$K set env deploy/checkoutservice SHIPPING_SERVICE_ADDR=shippingservice:5051
