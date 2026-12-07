#!/usr/bin/env bash
# adservice livenessProbe made aggressive (no initial delay, 1s timeout, failureThreshold 1) so the JVM is killed before it starts (maxSurge=0 rollout)
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy adservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K patch deploy adservice --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/livenessProbe","value":{"grpc":{"port":9555},"initialDelaySeconds":0,"periodSeconds":2,"timeoutSeconds":1,"failureThreshold":1}}]'
