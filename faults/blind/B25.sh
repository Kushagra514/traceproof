#!/usr/bin/env bash
# cartservice Service targetPort changed 7070->7071; the bad port bites when frontend pods are routinely rolled 60 s later and open new connections
set -euo pipefail
K="kubectl --context kind-traceproof -n default"
$K patch svc cartservice --type=json -p '[{"op":"replace","path":"/spec/ports/0/targetPort","value":7071}]'
sleep 60
$K rollout restart deploy/frontend
