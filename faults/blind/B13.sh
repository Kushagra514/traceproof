#!/usr/bin/env bash
# currencyservice image moved to a mistyped registry path (microservice-demo) with Recreate strategy -> ImagePullBackOff
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch deploy currencyservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null}}}'
$K set image deploy/currencyservice server=us-central1-docker.pkg.dev/online-boutique-ci/microservice-demo/currencyservice:v0.10.7
