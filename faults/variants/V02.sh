#!/usr/bin/env bash
# recommendationservice memory limit too small
set -euo pipefail
kubectl set resources deploy/recommendationservice --requests=memory=16Mi --limits=memory=32Mi
