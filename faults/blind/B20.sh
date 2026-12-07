#!/usr/bin/env bash
# redis-cart restarted with requirepass (security hardening) but cartservice was not given the password -> NOAUTH
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy redis-cart -p '{"spec":{"template":{"spec":{"containers":[{"name":"redis","args":["redis-server","--requirepass","hardened-pass-123"]}]}}}}'
