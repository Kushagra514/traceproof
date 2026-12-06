#!/usr/bin/env bash
# F9 recommendationservice points at a catalog host that does not exist
set -euo pipefail
kubectl set env deploy/recommendationservice PRODUCT_CATALOG_SERVICE_ADDR=productcatalogservice-x:3550
echo "F09 injected at $(date -u +%H:%M:%SZ)"
