#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# redis-cart: started with --maxmemory 1mb --maxmemory-policy noeviction -> writes rejected with OOM once full (normal rolling update).
$K patch deploy/redis-cart -p '{"spec":{"template":{"spec":{"containers":[{"name":"redis","args":["redis-server","--maxmemory","1mb","--maxmemory-policy","noeviction"]}]}}}}'
