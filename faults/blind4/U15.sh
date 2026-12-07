#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# recommendationservice: dnsPolicy None with only an external nameserver (8.8.8.8) -> cannot resolve cluster Service names (normal rolling update).
$K patch deploy/recommendationservice -p '{"spec":{"template":{"spec":{"dnsPolicy":"None","dnsConfig":{"nameservers":["8.8.8.8"]}}}}}'
