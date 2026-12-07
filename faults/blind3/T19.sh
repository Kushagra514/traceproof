#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# redis-cart configured to snapshot every 5s into a read-only dir (/usr/local/bin) with stop-writes-on-bgsave-error on: writes fail with MISCONF. Default rolling update.
$K patch deploy redis-cart --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/args","value":["redis-server","--dir","/usr/local/bin","--save","5 1","--stop-writes-on-bgsave-error","yes"]}]'
