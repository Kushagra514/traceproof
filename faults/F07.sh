#!/usr/bin/env bash
# F7 frontend points at wrong catalog port
set -euo pipefail
kubectl set env deploy/frontend PRODUCT_CATALOG_SERVICE_ADDR=productcatalogservice:3551
echo "F07 injected at $(date -u +%H:%M:%SZ)"
