#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# adservice: CPU request/limit set to 16 cores -> new pod Pending (Insufficient cpu). Recreate strategy.
$K patch deploy/adservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
$K set resources deploy/adservice -c server --requests=cpu=16 --limits=cpu=16
