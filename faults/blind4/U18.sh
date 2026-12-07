#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# DECOY: paymentservice image swapped to the shippingservice image (copy-paste in manifest; pod stays Ready) -> 120 s later harmless env change on adservice.
$K set image deploy/paymentservice server=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/shippingservice:v0.10.7
sleep 120
$K set env deploy/adservice LOG_FORMAT=json
