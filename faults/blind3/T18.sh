#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# redis-cart restarted with requirepass enabled, but cartservice REDIS_ADDR has no password; default rolling update.
$K patch deploy redis-cart --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/args","value":["redis-server","--requirepass","blind-test-pass"]}]'
