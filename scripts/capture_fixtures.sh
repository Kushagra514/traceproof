#!/usr/bin/env bash
# Break the shop with each fault, wait, save a bundle to fixtures/<ID>.json.gz, reset. Takes ~35 min.
# Needs: cluster up, `kubectl port-forward svc/jaeger 16686:16686` running (Jaeger part is optional).
set -uo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
snap(){ (cd backend && ../$PY -m collect.bundle "$1" "../fixtures/$1.json.gz" 2>&1 | grep -v Warning); }
./faults/reset.sh; sleep 60; snap healthy
for id in ${@:-F01 F02 F03 F04 F05 F06 F07 F08 F09 F10 F11}; do
  echo "=== $id"; ./faults/reset.sh; sleep 45
  S=./faults/$id.sh; [ -x "$S" ] || S=./faults/variants/$id.sh; "$S" >/dev/null; sleep $([ "$id" = F10 -o "$id" = F11 ] && echo 75 || echo 100)
  snap "$id"
done
if [ "${DECOY_V10:-0}" = 1 ]; then
  echo "=== V10 (V03 + decoy)"; ./faults/reset.sh; sleep 45
  ./faults/variants/V10.sh >/dev/null; sleep 150; kubectl rollout restart deploy/emailservice >/dev/null; sleep 40; snap V10
fi
if [ $# -eq 0 ]; then
  echo "=== F12 (F08 + decoy)"; ./faults/reset.sh; sleep 45
  ./faults/F08.sh >/dev/null; sleep 150; ./faults/F12.sh >/dev/null; sleep 40; snap F12
fi
./faults/reset.sh; echo "ALL DONE"
