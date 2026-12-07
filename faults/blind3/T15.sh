#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# checkoutservice given nodeSelector disktype=ssd (no node has it), with Recreate strategy; pod stays Pending.
$K patch deploy checkoutservice --type=json -p '[{"op":"replace","path":"/spec/strategy","value":{"type":"Recreate"}},{"op":"add","path":"/spec/template/spec/nodeSelector","value":{"disktype":"ssd"}}]'
