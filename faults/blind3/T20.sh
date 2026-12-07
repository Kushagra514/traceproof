#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Harmless: recommendationservice scaled from 1 to 2 replicas.
$K scale deploy/recommendationservice --replicas=2
