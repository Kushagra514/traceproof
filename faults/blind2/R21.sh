#!/usr/bin/env bash
# No-effect: frontend scaled up from 1 to 3 replicas ahead of a sale.
set -euo pipefail
kubectl scale deploy/frontend --replicas=3
