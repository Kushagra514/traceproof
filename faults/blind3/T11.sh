#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Debug change sets frontend container runAsUser=0 while pod requires runAsNonRoot, with Recreate strategy; kubelet refuses to start it.
$K patch deploy frontend --type=json -p '[{"op":"replace","path":"/spec/strategy","value":{"type":"Recreate"}},{"op":"add","path":"/spec/template/spec/containers/0/securityContext/runAsUser","value":0}]'
