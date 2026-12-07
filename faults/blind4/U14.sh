#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# LATENT: recommendationservice envFrom references missing ConfigMap 'recommendation-tuning' -> new pod stuck CreateContainerConfigError; default rolling update keeps the old pod serving.
$K patch deploy/recommendationservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","envFrom":[{"configMapRef":{"name":"recommendation-tuning"}}]}]}}}}'
