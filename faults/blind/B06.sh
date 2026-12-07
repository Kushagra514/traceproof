#!/usr/bin/env bash
# shippingservice PORT env changed to 50052 while Service and probes still use 50051 (maxSurge=0 rollout)
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy shippingservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K set env deploy/shippingservice PORT=50052
