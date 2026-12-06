#!/usr/bin/env bash
# frontend points at a shipping host that does not exist
set -euo pipefail
kubectl set env deploy/frontend SHIPPING_SERVICE_ADDR=shippingservice-typo:50051
