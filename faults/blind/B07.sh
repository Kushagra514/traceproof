#!/usr/bin/env bash
# paymentservice now reads an API key from Secret payment-gateway-creds, which was never created (Recreate strategy) -> CreateContainerConfigError
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy paymentservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
$K patch deploy paymentservice --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/env/-","value":{"name":"GATEWAY_API_KEY","valueFrom":{"secretKeyRef":{"name":"payment-gateway-creds","key":"api-key"}}}}]'
