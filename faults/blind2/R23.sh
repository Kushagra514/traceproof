#!/usr/bin/env bash
# No-effect: kubectl rollout restart of cartservice (routine restart; cart state lives in redis-cart, so nothing is lost).
set -euo pipefail
kubectl rollout restart deploy/cartservice
