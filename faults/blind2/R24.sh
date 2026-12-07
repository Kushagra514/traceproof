#!/usr/bin/env bash
# Decoy. Real fault: currencyservice memory limit cut to 24Mi, so the Node.js process is OOMKilled (deployment uses maxSurge=0/maxUnavailable=1, so the old pod is replaced). About 2 minutes later an unrelated harmless change: recommendationservice CPU request bumped 100m->120m (normal rolling update).
set -euo pipefail
kubectl patch deploy currencyservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
kubectl set resources deploy/currencyservice -c server --requests=memory=16Mi --limits=memory=24Mi
sleep 120
kubectl set resources deploy/recommendationservice -c server --requests=cpu=120m
