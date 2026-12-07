#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# Harmless: emailservice CPU request raised 100m -> 150m (limit unchanged); default rolling update.
$K set resources deploy/emailservice -c server --requests=cpu=150m
