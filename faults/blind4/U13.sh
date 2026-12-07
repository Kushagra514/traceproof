#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# currencyservice: env var now reads from Secret 'currency-api-credentials' that was never created -> CreateContainerConfigError. Recreate strategy.
$K patch deploy/currencyservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
$K patch deploy/currencyservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","env":[{"name":"EXCHANGE_API_KEY","valueFrom":{"secretKeyRef":{"name":"currency-api-credentials","key":"api-key"}}}]}]}}}}'
