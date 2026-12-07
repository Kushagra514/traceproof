#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# shippingservice: harmless config change, adds LOG_LEVEL=debug (normal rolling update with surge).
$K set env deploy/shippingservice LOG_LEVEL=debug
