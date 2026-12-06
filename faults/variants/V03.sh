#!/usr/bin/env bash
# checkoutservice points at wrong payment port
set -euo pipefail
kubectl set env deploy/checkoutservice PAYMENT_SERVICE_ADDR=paymentservice:5000
