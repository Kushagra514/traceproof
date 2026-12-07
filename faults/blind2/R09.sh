#!/usr/bin/env bash
# recommendationservice Service targetPort is changed to 8081 while the pods still listen on 8080; the same release restarts the recommendationservice pods, so clients must reconnect and their new connections are refused.
set -euo pipefail
kubectl patch svc recommendationservice --type=json -p '[{"op":"replace","path":"/spec/ports/0/targetPort","value":8081}]'
kubectl rollout restart deploy/recommendationservice
