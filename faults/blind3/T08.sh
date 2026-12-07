#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# productcatalogservice Service targetPort changed to 3551 (pods listen on 3550); Service has no working backend.
$K patch svc productcatalogservice --type=json -p '[{"op":"replace","path":"/spec/ports/0/targetPort","value":3551}]'
