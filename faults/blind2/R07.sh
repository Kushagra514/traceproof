#!/usr/bin/env bash
# A tuning ConfigMap is attached to productcatalogservice via envFrom and contains EXTRA_LATENCY=3s (a leftover load-test setting), so every catalog call becomes slow.
set -euo pipefail
kubectl apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: productcatalog-tuning
  labels:
    traceproof-blind: "1"
data:
  EXTRA_LATENCY: "3s"
EOF
kubectl patch deploy productcatalogservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","envFrom":[{"configMapRef":{"name":"productcatalog-tuning"}}]}]}}}}'
