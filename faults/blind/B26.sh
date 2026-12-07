#!/usr/bin/env bash
# default-deny ingress NetworkPolicy on paymentservice; checkoutservice is routinely restarted 60 s later so it must open new connections to payment
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
cat <<EOT | $K apply -f -
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: paymentservice-lockdown
  labels:
    traceproof-blind: "1"
spec:
  podSelector:
    matchLabels:
      app: paymentservice
  policyTypes:
  - Ingress
EOT
sleep 60
$K rollout restart deploy/checkoutservice
