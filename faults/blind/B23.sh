#!/usr/bin/env bash
# DECOY: checkoutservice PAYMENT_SERVICE_ADDR set to wrong port paymentservice:50052; 120 s later paymentservice gets a harmless rollout restart
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K set env deploy/checkoutservice PAYMENT_SERVICE_ADDR=paymentservice:50052
sleep 120
$K rollout restart deploy/paymentservice
