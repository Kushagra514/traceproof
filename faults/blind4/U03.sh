#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# frontend: hostAliases pins 'cartservice' to a stale ClusterIP (10.96.0.250) in /etc/hosts (normal rolling update).
$K patch deploy/frontend -p '{"spec":{"template":{"spec":{"hostAliases":[{"ip":"10.96.0.250","hostnames":["cartservice"]}]}}}}'
