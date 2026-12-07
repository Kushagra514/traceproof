#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# productcatalogservice: readinessProbe initialDelaySeconds raised to 900 (pod stays NotReady 15 min). Recreate strategy so no old pod serves.
$K patch deploy/productcatalogservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
$K patch deploy/productcatalogservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","readinessProbe":{"initialDelaySeconds":900}}]}}}}'
