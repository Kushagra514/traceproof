#!/usr/bin/env bash
# emailservice is scaled to 0 replicas (cost-cutting script picks the wrong deployment).
set -euo pipefail
kubectl scale deploy/emailservice --replicas=0
