#!/usr/bin/env bash
# shippingservice CPU limit too small
set -euo pipefail
kubectl set resources deploy/shippingservice --requests=cpu=5m --limits=cpu=10m
