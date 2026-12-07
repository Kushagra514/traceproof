#!/usr/bin/env bash
# a default-deny ingress NetworkPolicy is applied to paymentservice pods (lockdown with no allow rules)
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
cat <<EOF | $K apply -f -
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
EOF
