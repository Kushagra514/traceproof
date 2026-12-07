#!/usr/bin/env bash
# cartservice container securityContext is changed to runAsUser: 0 (debugging leftover) while the pod requires runAsNonRoot; maxSurge=0/maxUnavailable=1 so the new pod fails with CreateContainerConfigError and the old one is gone.
set -euo pipefail
kubectl patch deploy cartservice -p '{"spec":{"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":0,"maxUnavailable":1}}}}'
kubectl patch deploy cartservice -p '{"spec":{"template":{"spec":{"containers":[{"name":"server","securityContext":{"runAsUser":0}}]}}}}'
