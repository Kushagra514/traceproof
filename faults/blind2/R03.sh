#!/usr/bin/env bash
# A namespace ResourceQuota is added with a pod cap one below the current pod count; then the productcatalogservice pod is evicted (simulated by deleting it, like a node-pressure eviction) and its replacement is rejected by the quota.
set -euo pipefail
n=$(kubectl get pods --no-headers --field-selector=status.phase=Running | wc -l)
cap=$((n-1))
kubectl apply -f - <<EOF
apiVersion: v1
kind: ResourceQuota
metadata:
  name: default-pod-cap
  labels:
    traceproof-blind: "1"
spec:
  hard:
    pods: "${cap}"
EOF
sleep 5
kubectl delete pod -l app=productcatalogservice --wait=false
