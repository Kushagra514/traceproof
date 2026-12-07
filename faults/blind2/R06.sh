#!/usr/bin/env bash
# currencyservice gets PORT=7001 (port renumbering done in the app config only) while probes and the Service still use 7000; the rollout strategy is maxSurge=0/maxUnavailable=1 (resource-saving), so the old pod is removed first and the new one never becomes ready.
set -euo pipefail
kubectl patch deploy currencyservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
kubectl set env deploy/currencyservice PORT=7001
