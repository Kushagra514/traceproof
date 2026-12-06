#!/usr/bin/env bash
# productcatalogservice Service selector matches nothing
set -euo pipefail
kubectl patch svc productcatalogservice -p '{"spec":{"selector":{"app":"catalog-x"}}}'
