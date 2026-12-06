#!/usr/bin/env bash
# Put the shop back to normal: re-apply the original manifest, then wait until all is ready.
set -euo pipefail
cd "$(dirname "$0")/.."
kubectl apply -f cluster/online-boutique.yaml >/dev/null
for d in $(kubectl get deploy -o name); do kubectl rollout status "$d" --timeout=180s; done
echo "Reset done: all deployments ready."
