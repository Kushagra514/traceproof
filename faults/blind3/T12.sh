#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# shippingservice pinned to a non-existent image tag (v0.10.7-hotfix1), rolled with maxSurge=0/maxUnavailable=1; ImagePullBackOff and no shipping pod.
$K patch deploy shippingservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
$K set image deploy/shippingservice server=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/shippingservice:v0.10.7-hotfix1
