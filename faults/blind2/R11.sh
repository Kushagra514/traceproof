#!/usr/bin/env bash
# checkoutservice Service port is 'standardised' from 5050 to 5000 while frontend still dials checkoutservice:5050; the same release restarts checkoutservice, so frontend has to reconnect and its new connections fail.
set -euo pipefail
kubectl patch svc checkoutservice --type=json -p '[{"op":"replace","path":"/spec/ports/0/port","value":5000}]'
kubectl rollout restart deploy/checkoutservice
