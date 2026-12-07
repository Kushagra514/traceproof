#!/usr/bin/env bash
# a LimitRange caps container memory at 128Mi, then the adservice pod (limit 300Mi) is evicted and its replacement is rejected
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
cat <<EOF | $K apply -f -
apiVersion: v1
kind: LimitRange
metadata:
  name: container-mem-cap
  labels:
    traceproof-blind: "1"
spec:
  limits:
  - type: Container
    max:
      memory: 128Mi
EOF
$K delete pod -l app=adservice --wait=false
