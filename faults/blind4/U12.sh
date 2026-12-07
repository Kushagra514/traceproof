#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# adservice: harmless change, memory limit raised 300Mi -> 400Mi (normal rolling update).
$K set resources deploy/adservice -c server --limits=memory=400Mi
