#!/usr/bin/env bash
# shippingservice is switched to the Recreate strategy and given a CPU request bigger than the node (typo: 32 cores instead of 32m), so the old pod is removed and the new one stays Pending (unschedulable).
set -euo pipefail
kubectl patch deploy shippingservice -p '{"spec":{"strategy":{"type":"Recreate","rollingUpdate":null},"template":{"spec":{"containers":[{"name":"server","resources":{"requests":{"cpu":"32"},"limits":{"cpu":"32"}}}]}}}}'
