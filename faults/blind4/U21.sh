#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# productcatalogservice: harmless scale-up 1 -> 2 replicas.
$K scale deploy/productcatalogservice --replicas=2
