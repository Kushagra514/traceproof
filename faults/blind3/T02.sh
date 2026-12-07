#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Memory "right-sizing" sets recommendationservice request+limit to 40Mi (below its working set); single replica rolled with maxSurge=0/maxUnavailable=1.
$K patch deploy recommendationservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K set resources deploy/recommendationservice -c server --requests=memory=40Mi --limits=memory=40Mi
