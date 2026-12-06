#!/usr/bin/env bash
# Make a kubeconfig for the read-only ServiceAccount (traceproof-reader, built-in `view` role).
# The investigator uses this file (READER_KUBECONFIG). It can look, not change. Token lasts 24 h; re-run to renew.
set -euo pipefail
OUT="${1:-$(cd "$(dirname "$0")/.." && pwd)/.kube/reader.kubeconfig}"
mkdir -p "$(dirname "$OUT")"
SERVER=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
CA=$(kubectl config view --minify --raw -o jsonpath='{.clusters[0].cluster.certificate-authority-data}')
TOKEN=$(kubectl create token traceproof-reader --duration=24h)
cat > "$OUT" <<EOF
apiVersion: v1
kind: Config
clusters:
- name: traceproof
  cluster: {server: $SERVER, certificate-authority-data: $CA}
users:
- name: traceproof-reader
  user: {token: $TOKEN}
contexts:
- name: reader
  context: {cluster: traceproof, user: traceproof-reader}
current-context: reader
EOF
chmod 600 "$OUT"
echo "wrote $OUT"
echo -n "can read pods: "; KUBECONFIG="$OUT" kubectl auth can-i list pods
echo -n "can delete pods: "; KUBECONFIG="$OUT" kubectl auth can-i delete pods || true
echo -n "can read secrets: "; KUBECONFIG="$OUT" kubectl auth can-i get secrets || true
