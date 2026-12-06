#!/usr/bin/env bash
# decoy: V03 then a later restart of emailservice
set -euo pipefail
kubectl set env deploy/checkoutservice PAYMENT_SERVICE_ADDR=paymentservice:5000
