#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# LATENT: checkoutservice EMAIL_SERVICE_ADDR points at the container port (emailservice:8080) instead of the Service port 5000.
$K set env deploy/checkoutservice EMAIL_SERVICE_ADDR=emailservice:8080
