#!/usr/bin/env bash
# productcatalogservice is deployed with an image tag that was never pushed (v0.10.99); maxSurge=0/maxUnavailable=1 so the old pod is removed and the new one is stuck in ImagePullBackOff.
set -euo pipefail
kubectl patch deploy productcatalogservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
kubectl set image deploy/productcatalogservice server=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/productcatalogservice:v0.10.99
