#!/usr/bin/env bash
# emailservice image bumped to a tag that was never pushed (v0.10.70) with default rolling update -> new pod ImagePullBackOff, rollout stuck
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K set image deploy/emailservice server=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/emailservice:v0.10.70
