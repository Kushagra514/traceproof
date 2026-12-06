#!/usr/bin/env bash
# F5 shippingservice Service selector matches no pods
set -euo pipefail
kubectl patch svc shippingservice -p '{"spec":{"selector":{"app":"shippingservice-x"}}}'
echo "F05 injected at $(date -u +%H:%M:%SZ)"
