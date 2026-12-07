#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Decoy: productcatalogservice CPU limit cut to 5m (heavy throttling), then ~120s later a harmless env change rolls adservice.
$K set resources deploy/productcatalogservice -c server --limits=cpu=5m --requests=cpu=5m
sleep 120
$K set env deploy/adservice JAVA_TOOL_OPTIONS_EXTRA=-Dfoo=bar
