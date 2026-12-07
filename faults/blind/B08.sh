#!/usr/bin/env bash
# redis-cart restarted with --maxmemory 1mb --maxmemory-policy noeviction, so cart writes are refused (OOM command not allowed)
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy redis-cart -p '{"spec":{"template":{"spec":{"containers":[{"name":"redis","args":["redis-server","--maxmemory","1mb","--maxmemory-policy","noeviction"]}]}}}}'
