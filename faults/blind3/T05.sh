#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# paymentservice gets an env var from a Secret that was never created in this namespace, with Recreate strategy; new pod stuck in CreateContainerConfigError.
$K patch deploy paymentservice --type=json -p '[{"op":"replace","path":"/spec/strategy","value":{"type":"Recreate"}},{"op":"add","path":"/spec/template/spec/containers/0/env/-","value":{"name":"PAYMENT_GATEWAY_KEY","valueFrom":{"secretKeyRef":{"name":"payment-gateway-credentials","key":"api-key"}}}}]'
