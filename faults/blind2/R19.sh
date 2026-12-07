#!/usr/bin/env bash
# redis-cart is restarted with --maxmemory 1mb and noeviction (bad memory-cap rollout), so Redis refuses writes with OOM errors once its tiny budget is used.
set -euo pipefail
kubectl patch deploy redis-cart -p '{"spec":{"template":{"spec":{"containers":[{"name":"redis","args":["redis-server","--maxmemory","1mb","--maxmemory-policy","noeviction"]}]}}}}'
