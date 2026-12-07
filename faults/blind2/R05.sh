#!/usr/bin/env bash
# checkoutservice config change points PAYMENT_SERVICE_ADDR at the wrong port (50052), so every checkout fails to reach payment.
set -euo pipefail
kubectl set env deploy/checkoutservice PAYMENT_SERVICE_ADDR=paymentservice:50052
