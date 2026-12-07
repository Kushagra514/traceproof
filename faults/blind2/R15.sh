#!/usr/bin/env bash
# frontend livenessProbe path changed to /healthz-v2, which the app does not serve (404); readiness is untouched so the rollout completes, then the kubelet keeps killing the container.
set -euo pipefail
kubectl patch deploy frontend --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/livenessProbe/httpGet/path","value":"/healthz-v2"}]'
