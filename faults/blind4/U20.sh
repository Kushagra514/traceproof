#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# checkoutservice: CURRENCY_SERVICE_ADDR moved to ConfigMap 'checkout-endpoints' whose value was copied from another namespace (currencyservice.prod.svc.cluster.local:7000).
$K create configmap checkout-endpoints --from-literal=CURRENCY_SERVICE_ADDR=currencyservice.prod.svc.cluster.local:7000 --dry-run=client -o yaml | $K label --local -f - traceproof-blind=1 -o yaml | $K apply -f -
$K patch deploy/checkoutservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","env":[{"name":"CURRENCY_SERVICE_ADDR","value":null,"valueFrom":{"configMapKeyRef":{"name":"checkout-endpoints","key":"CURRENCY_SERVICE_ADDR"}}}]}]}}}}'
