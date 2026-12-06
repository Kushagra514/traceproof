#!/usr/bin/env bash
# checkoutservice scaled to zero
set -euo pipefail
kubectl scale deploy/checkoutservice --replicas=0
