#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# CI copy-paste: currencyservice deployed with the paymentservice image (same language, starts and passes health checks, wrong API). Default rolling update.
$K set image deploy/currencyservice server=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/paymentservice:v0.10.7
