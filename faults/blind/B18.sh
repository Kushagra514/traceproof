#!/usr/bin/env bash
# emailservice gets nodeSelector disktype=ssd (no node has it) with Recreate strategy -> pod Pending
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy emailservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null},"template":{"spec":{"nodeSelector":{"disktype":"ssd"}}}}}'
