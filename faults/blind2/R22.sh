#!/usr/bin/env bash
# No-effect: paymentservice memory and CPU limits raised (128Mi->512Mi, 200m->500m), triggering a normal rolling update.
set -euo pipefail
kubectl set resources deploy/paymentservice -c server --requests=cpu=100m,memory=64Mi --limits=cpu=500m,memory=512Mi
