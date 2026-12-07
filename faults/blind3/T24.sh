#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Decoy: paymentservice command changed to a non-existent entrypoint (node server.js), maxSurge=0/maxUnavailable=1; ~120s later a harmless annotation rolls recommendationservice.
$K patch deploy paymentservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K patch deploy paymentservice --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/command","value":["node","server.js"]}]'
sleep 120
$K patch deploy recommendationservice -p '{"spec":{"template":{"metadata":{"annotations":{"example.com/owner":"team-recs"}}}}}'
