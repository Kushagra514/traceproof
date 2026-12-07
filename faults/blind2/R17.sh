#!/usr/bin/env bash
# currencyservice gets a nodeSelector disktype=ssd that no node has; the new pod is Pending (unschedulable). Default rolling update, so the old pod may keep serving (stuck rollout).
set -euo pipefail
kubectl patch deploy currencyservice -p '{"spec":{"template":{"spec":{"nodeSelector":{"disktype":"ssd"}}}}}'
