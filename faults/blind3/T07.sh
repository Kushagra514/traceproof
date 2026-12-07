#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Stale hostAliases entry left in frontend after a migration pins cartservice to an old IP (10.96.200.200); default rolling update.
$K patch deploy frontend -p '{"spec":{"template":{"spec":{"hostAliases":[{"ip":"10.96.200.200","hostnames":["cartservice"]}]}}}}'
