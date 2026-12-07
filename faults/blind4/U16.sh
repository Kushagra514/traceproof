#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# cartservice: container securityContext runAsUser=0 conflicts with pod runAsNonRoot=true -> CreateContainerConfigError. Recreate strategy.
$K patch deploy/cartservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
$K patch deploy/cartservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","securityContext":{"runAsUser":0}}]}}}}'
