#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# adservice (JVM, slow start) gets a too-strict startupProbe (2 x 2s); killed before it is up. Rolled with maxSurge=0/maxUnavailable=1.
$K patch deploy adservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K patch deploy adservice --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/startupProbe","value":{"grpc":{"port":9555},"periodSeconds":2,"failureThreshold":2,"timeoutSeconds":1}}]'
