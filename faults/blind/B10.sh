#!/usr/bin/env bash
# cartservice Service targetPort changed from 7070 to 7071, so the Service sends traffic to a closed port
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch svc cartservice --type=json -p '[{"op":"replace","path":"/spec/ports/0/targetPort","value":7071}]'
