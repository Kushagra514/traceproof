#!/usr/bin/env bash
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
# emailservice PORT moved into a new ConfigMap with the wrong value (8081 vs 8080 probes); default rolling update, so the old pod may keep serving (latent).
$K apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: email-settings
  labels: {traceproof-blind: "1"}
data:
  PORT: "8081"
EOF
$K patch deploy emailservice --type=json -p '[{"op":"test","path":"/spec/template/spec/containers/0/env/0/name","value":"PORT"},{"op":"replace","path":"/spec/template/spec/containers/0/env/0","value":{"name":"PORT","valueFrom":{"configMapKeyRef":{"name":"email-settings","key":"PORT"}}}}]'
