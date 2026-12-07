#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# LATENT: PodDisruptionBudget maxUnavailable=0 on paymentservice (single replica) -> blocks any voluntary eviction/node drain.
cat <<'Y' | $K apply -f -
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: paymentservice-pdb
  labels: {traceproof-blind: "1"}
spec:
  maxUnavailable: 0
  selector:
    matchLabels: {app: paymentservice}
Y
