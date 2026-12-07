#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# cartservice switched to dnsPolicy None with a wrong nameserver (10.96.0.99); it cannot resolve redis-cart. Default rolling update.
$K patch deploy cartservice -p '{"spec":{"template":{"spec":{"dnsPolicy":"None","dnsConfig":{"nameservers":["10.96.0.99"],"searches":["default.svc.cluster.local","svc.cluster.local","cluster.local"],"options":[{"name":"ndots","value":"5"}]}}}}}'
