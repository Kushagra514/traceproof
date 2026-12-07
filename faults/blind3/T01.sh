#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Platform adds a namespace LimitRange (max 100Mi memory per container), then cartservice is restarted (maxSurge=0/maxUnavailable=1); its 128Mi limit is now rejected so no new pod can be created.
$K apply -f - <<EOF
apiVersion: v1
kind: LimitRange
metadata:
  name: container-limits
  labels: {traceproof-blind: "1"}
spec:
  limits:
  - type: Container
    max: {memory: 100Mi}
EOF
$K patch deploy cartservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K rollout restart deploy/cartservice
