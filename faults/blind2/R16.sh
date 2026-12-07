#!/usr/bin/env bash
# emailservice livenessProbe switched from native gRPC to an exec of /bin/grpc_health_probe, a binary not present in the image; readiness is untouched, so the rollout completes and then the container is restarted over and over.
set -euo pipefail
kubectl patch deploy emailservice --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/livenessProbe","value":{"exec":{"command":["/bin/grpc_health_probe","-addr=:8080"]},"periodSeconds":10,"failureThreshold":3}}]'
