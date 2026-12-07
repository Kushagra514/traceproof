#!/usr/bin/env bash
# A 'lock down cart' NetworkPolicy allows ingress to cartservice only from frontend, forgetting checkoutservice; shipped with a cartservice restart so all connections are new. (Whether it bites depends on the CNI enforcing NetworkPolicy.)
set -euo pipefail
kubectl apply -f - <<EOF
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: cartservice-allow-frontend-only
  labels:
    traceproof-blind: "1"
spec:
  podSelector:
    matchLabels:
      app: cartservice
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: frontend
    ports:
    - port: 7070
      protocol: TCP
EOF
kubectl rollout restart deploy/cartservice
