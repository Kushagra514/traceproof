#!/usr/bin/env bash
# a namespace ResourceQuota caps pods below current usage, then the currencyservice pod is evicted and cannot be recreated
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
n=$($K get pods --field-selector=status.phase=Running --no-headers | wc -l)
cat <<EOF | $K apply -f -
apiVersion: v1
kind: ResourceQuota
metadata:
  name: default-pod-quota
  labels:
    traceproof-blind: "1"
spec:
  hard:
    pods: "$((n-1))"
EOF
$K delete pod -l app=currencyservice --wait=false
