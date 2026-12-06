#!/usr/bin/env bash
# F11 currencyservice readiness probe on wrong port -> new pod never Ready (old pod keeps serving)
set -euo pipefail
kubectl patch deploy currencyservice --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/grpc/port","value":9999}]'
echo "F11 injected at $(date -u +%H:%M:%SZ)"
