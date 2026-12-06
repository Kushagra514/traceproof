#!/usr/bin/env bash
# adservice scaled to zero
set -euo pipefail
kubectl scale deploy/adservice --replicas=0
