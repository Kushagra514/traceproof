#!/usr/bin/env bash
# Someone 'right-sizes' recommendationservice and sets its memory limit far below what the Python process needs (20Mi), so it is OOMKilled. The deployment uses maxSurge=0/maxUnavailable=1 (common for single-replica services), so the old pod is replaced, not kept.
set -euo pipefail
kubectl patch deploy recommendationservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
kubectl set resources deploy/recommendationservice -c server --requests=memory=16Mi --limits=memory=20Mi
