#!/usr/bin/env bash
# Decoy. Real fault: adservice (JVM) memory limit cut to 64Mi, so it is OOMKilled (deployment uses maxSurge=0/maxUnavailable=1, so the old pod is replaced). About 2 minutes later an unrelated harmless change: shippingservice gets a new LOG_FORMAT env var (normal rolling update).
set -euo pipefail
kubectl patch deploy adservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
kubectl set resources deploy/adservice -c server --requests=memory=48Mi --limits=memory=64Mi
sleep 120
kubectl set env deploy/shippingservice LOG_FORMAT=json
