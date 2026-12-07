#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# shippingservice: Service port changed 50051 -> 50052 (targetPort unchanged); clients still dial :50051. Restore with JSON patch before reset.
$K patch svc shippingservice --type=json -p '[{"op":"replace","path":"/spec/ports/0/port","value":50052}]'
