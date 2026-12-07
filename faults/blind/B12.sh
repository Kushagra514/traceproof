#!/usr/bin/env bash
# the recommendationservice Service object is deleted (cleanup script removed the wrong Service)
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K delete svc recommendationservice
