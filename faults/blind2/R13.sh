#!/usr/bin/env bash
# Copy-paste error in the release: shippingservice is deployed with the paymentservice image. It starts, listens on the same port and passes health checks, but does not implement the Shipping API.
set -euo pipefail
kubectl set image deploy/shippingservice server=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/paymentservice:v0.10.7
