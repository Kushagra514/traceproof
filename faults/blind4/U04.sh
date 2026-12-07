#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# redis-cart: password auth enabled (requirepass from a new Secret) but cartservice not given the password (credential rotation half-done).
$K create secret generic redis-cart-auth --from-literal=password=rotated-pw-2026 --dry-run=client -o yaml | $K label --local -f - traceproof-blind=1 -o yaml | $K apply -f -
$K patch deploy/redis-cart -p '{"spec":{"template":{"spec":{"containers":[{"name":"redis","args":["redis-server","--requirepass","$(REDIS_PASSWORD)"],"env":[{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"name":"redis-cart-auth","key":"password"}}}]}]}}}}'
