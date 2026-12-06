#!/usr/bin/env bash
# Put the shop back to normal. Deletes the shop's deployments (not Jaeger) and re-creates them from the
# manifest, so every fault starts from a clean revision 1 and nothing injected earlier can linger.
set -euo pipefail
cd "$(dirname "$0")/.."
kubectl get deploy -o name | grep -v jaeger | xargs -r kubectl delete --wait=true >/dev/null
kubectl apply -f cluster/online-boutique.yaml >/dev/null
for d in $(kubectl get deploy -o name); do kubectl rollout status "$d" --timeout=240s >/dev/null; done
echo "Reset done: all deployments ready."
