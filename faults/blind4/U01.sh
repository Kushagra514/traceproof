#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# paymentservice: PORT env changed to 50052 (app listens on wrong port; probes/Service still on 50051). Recreate strategy so the old pod does not keep serving.
$K patch deploy/paymentservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
$K set env deploy/paymentservice PORT=50052
