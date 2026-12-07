#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# namespace ResourceQuota pods=12 (below current 13) then checkoutservice rolled with maxSurge=0 -> old pod removed, new pod forbidden by quota.
cat <<'Y' | $K apply -f -
apiVersion: v1
kind: ResourceQuota
metadata:
  name: default-pod-quota
  labels: {traceproof-blind: "1"}
spec:
  hard:
    pods: "12"
Y
$K patch deploy/checkoutservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K rollout restart deploy/checkoutservice
