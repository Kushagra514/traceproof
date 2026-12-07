#!/usr/bin/env bash
# NO EFFECT: shippingservice gets LOG_LEVEL=debug (rollout) and a PodDisruptionBudget minAvailable=1
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K set env deploy/shippingservice LOG_LEVEL=debug
cat <<EOF | $K apply -f -
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: shippingservice-pdb
  labels:
    traceproof-blind: "1"
spec:
  minAvailable: 1
  selector:
    matchLabels:
      app: shippingservice
EOF
