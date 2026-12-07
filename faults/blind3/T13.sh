#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# productcatalogservice livenessProbe pointed at the wrong port (3555); pod passes readiness but is killed by liveness repeatedly. Default rolling update.
$K patch deploy productcatalogservice --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/livenessProbe/grpc/port","value":3555}]'
