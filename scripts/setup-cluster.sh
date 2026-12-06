#!/usr/bin/env bash
# Creates the kind cluster and installs Online Boutique, Jaeger, metrics-server and the read-only account.
# Safe to re-run. Needs Docker running with about 6 GB of memory.
set -euo pipefail
cd "$(dirname "$0")/.."
NAME=traceproof
METRICS=https://github.com/kubernetes-sigs/metrics-server/releases/download/v0.9.1/components.yaml

[ -f cluster/online-boutique.yaml ] || .venv/bin/python scripts/build_manifest.py

if kind get clusters 2>/dev/null | grep -qx "$NAME"; then echo "cluster $NAME exists"; else kind create cluster --config cluster/kind.yaml; fi
kubectl config use-context "kind-$NAME" >/dev/null

echo "== Jaeger =="
kubectl apply -f cluster/jaeger.yaml
echo "== Online Boutique =="
kubectl apply -f cluster/online-boutique.yaml
echo "== metrics-server (needs --kubelet-insecure-tls on kind) =="
kubectl apply -f "$METRICS"
kubectl -n kube-system patch deploy metrics-server --type=json \
  -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]' 2>/dev/null || true
echo "== read-only investigator account =="
kubectl create serviceaccount traceproof-reader --dry-run=client -o yaml | kubectl apply -f -
kubectl create clusterrolebinding traceproof-reader --clusterrole=view \
  --serviceaccount=default:traceproof-reader --dry-run=client -o yaml | kubectl apply -f -

echo "== waiting for pods (up to 10 min) =="
kubectl wait --for=condition=available deployment --all --timeout=600s
kubectl get pods
cat <<'E'

Shop:    kubectl port-forward svc/frontend 8080:80      then open http://localhost:8080
Jaeger:  kubectl port-forward svc/jaeger 16686:16686    then open http://localhost:16686
Token:   kubectl create token traceproof-reader --duration=48h
E
