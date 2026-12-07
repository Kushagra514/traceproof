#!/usr/bin/env bash
# frontend livenessProbe path changed to /healthz (endpoint is /_healthz), so the kubelet keeps killing a healthy frontend
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy frontend --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/livenessProbe/httpGet/path","value":"/healthz"}]'
