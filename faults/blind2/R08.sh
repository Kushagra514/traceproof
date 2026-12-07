#!/usr/bin/env bash
# paymentservice release references a Secret (payment-gateway-credentials) that was never created in this namespace; rollout is maxSurge=0/maxUnavailable=1 so the old pod goes away and the new pod sits in CreateContainerConfigError.
set -euo pipefail
kubectl patch deploy paymentservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
kubectl patch deploy paymentservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","envFrom":[{"secretRef":{"name":"payment-gateway-credentials"}}]}]}}}}'
