#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Harmless: new unused ConfigMap plus a config-version annotation on the paymentservice pod template (rolls the pod; default rolling update).
$K apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: payment-feature-flags
  labels: {traceproof-blind: "1"}
data:
  new_checkout_banner: "false"
EOF
$K patch deploy paymentservice -p '{"spec":{"template":{"metadata":{"annotations":{"example.com/config-version":"2026-12-07"}}}}}'
