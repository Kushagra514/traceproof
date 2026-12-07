#!/usr/bin/env bash
# cartservice readinessProbe switched to an HTTP GET /healthz on its gRPC port (maxSurge=0 rollout), so the pod runs but never becomes Ready
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy cartservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K patch deploy cartservice --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe","value":{"httpGet":{"path":"/healthz","port":7070},"periodSeconds":5}}]'
