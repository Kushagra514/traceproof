#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# recommendationservice: memory limit cut to 40Mi (request 32Mi) -> OOMKilled. Recreate strategy so the old pod does not keep serving.
$K patch deploy/recommendationservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
$K set resources deploy/recommendationservice -c server --requests=memory=32Mi --limits=memory=40Mi
