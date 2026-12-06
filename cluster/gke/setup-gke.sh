#!/usr/bin/env bash
# Run TraceProof's test shop on real GKE (Google Kubernetes Engine) instead of kind. NOT run automatically:
# it creates billable Google Cloud resources. You need: a Google Cloud project with billing (free-trial credits work),
# the gcloud CLI logged in (`gcloud auth login`), and `gcloud components install gke-gcloud-auth-plugin`.
#   PROJECT=my-project REGION=asia-south1 ./cluster/gke/setup-gke.sh
# Delete it afterwards so it stops costing money:
#   gcloud container clusters delete traceproof --region "$REGION" --project "$PROJECT"
set -euo pipefail
: "${PROJECT:?set PROJECT=your-gcp-project-id}"
REGION="${REGION:-asia-south1}"
cd "$(dirname "$0")/../.."
gcloud services enable container.googleapis.com --project "$PROJECT"
gcloud container clusters create-auto traceproof --region "$REGION" --project "$PROJECT"
gcloud container clusters get-credentials traceproof --region "$REGION" --project "$PROJECT"
kubectl apply -f cluster/jaeger.yaml
kubectl apply -f cluster/online-boutique.yaml      # GKE nodes are amd64, so the shop's images run natively
kubectl create serviceaccount traceproof-reader --dry-run=client -o yaml | kubectl apply -f -
kubectl create clusterrolebinding traceproof-reader --clusterrole=view --serviceaccount=default:traceproof-reader --dry-run=client -o yaml | kubectl apply -f -
for d in $(kubectl get deploy -o name); do kubectl rollout status "$d" --timeout=600s; done
./cluster/reader-kubeconfig.sh
echo "Done. GKE has metrics built in. Start ./scripts/port-forwards.sh and the API as usual; every fault script works unchanged."
