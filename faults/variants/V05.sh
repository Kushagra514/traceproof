#!/usr/bin/env bash
# emailservice image tag does not exist
set -euo pipefail
kubectl set image deploy/emailservice server=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/emailservice:v0.0.0-bad
