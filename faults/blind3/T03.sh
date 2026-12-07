#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Unit typo: adservice CPU request/limit set to "64" (64 cores) instead of 64m, with Recreate strategy; pod cannot be scheduled.
$K patch deploy adservice --type=json -p '[{"op":"replace","path":"/spec/strategy","value":{"type":"Recreate"}}]'
$K set resources deploy/adservice -c server --requests=cpu=64 --limits=cpu=64
