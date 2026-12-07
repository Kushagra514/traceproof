#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# frontend scaled to 3 with required pod anti-affinity per hostname on a 1-node cluster; extra pods Pending. Default rolling update (latent).
$K patch deploy frontend -p '{"spec":{"replicas":3,"template":{"spec":{"affinity":{"podAntiAffinity":{"requiredDuringSchedulingIgnoredDuringExecution":[{"labelSelector":{"matchLabels":{"app":"frontend"}},"topologyKey":"kubernetes.io/hostname"}]}}}}}}'
