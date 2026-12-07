#!/usr/bin/env bash
# Run before every rehearsal and before the judges: checks everything a live demo needs. Changes nothing
# except renewing the read-only cluster login when it is about to expire (pass --no-renew to skip).
# Usage: ./scripts/preflight.sh
cd "$(dirname "$0")/.." || exit 1
fail=0
ok()   { printf "  \033[32mok\033[0m    %s\n" "$1"; }
bad()  { printf "  \033[31mFAIL\033[0m  %s\n        -> %s\n" "$1" "$2"; fail=1; }
warn() { printf "  \033[33mwarn\033[0m  %s\n        -> %s\n" "$1" "$2"; }

echo "TraceProof preflight $(date '+%H:%M:%S')"

# 1. cluster up and healthy
if kubectl --context kind-traceproof get nodes >/dev/null 2>&1; then
  notready=$(kubectl --context kind-traceproof get pods --no-headers 2>/dev/null | awk '{split($2,r,"/"); if (r[1]!=r[2] || $3!="Running") print}' | wc -l)
  total=$(kubectl --context kind-traceproof get pods --no-headers 2>/dev/null | wc -l)
  [ "$notready" -eq 0 ] && ok "cluster: $total pods Running and Ready" || bad "cluster: $notready of $total pods not Ready" "bash faults/reset.sh"
  kubectl --context kind-traceproof get nodes --no-headers | grep -q SchedulingDisabled && bad "node is cordoned" "kubectl --context kind-traceproof uncordon traceproof-control-plane"
else
  bad "cluster not reachable" "docker start traceproof-control-plane  (or ./scripts/setup-cluster.sh)"
fi

# 2. read-only login (24 h token): renew if missing, broken, or older than 20 h
RK=.kube/reader.kubeconfig
age_h=999; [ -f $RK ] && age_h=$(( ($(date +%s) - $(stat -c %Y $RK 2>/dev/null || stat -f %m $RK)) / 3600 ))
if [ "${1:-}" != "--no-renew" ] && { [ $age_h -ge 20 ] || ! KUBECONFIG=$RK kubectl auth can-i list pods >/dev/null 2>&1; }; then
  bash cluster/reader-kubeconfig.sh >/dev/null 2>&1 && echo "  renewed read-only login"
fi
if KUBECONFIG=$RK kubectl auth can-i list pods >/dev/null 2>&1; then
  KUBECONFIG=$RK kubectl auth can-i delete pods >/dev/null 2>&1 && bad "read-only login can DELETE pods" "check the traceproof-reader RBAC" || ok "read-only login works and cannot write"
else
  bad "read-only login does not work" "bash cluster/reader-kubeconfig.sh"
fi

# 3. port-forwards
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 localhost:8080/ || true)
[ "$code" = 200 ] && ok "shop reachable at localhost:8080" || bad "shop not reachable (HTTP $code)" "./scripts/port-forwards.sh  (in its own terminal)"
curl -s --max-time 5 localhost:16686/api/services >/dev/null && ok "Jaeger reachable at localhost:16686" || warn "Jaeger not reachable" "./scripts/port-forwards.sh"

# 4. full customer journey (home, product, add to cart, cart, checkout)
j=$(cd backend && ../.venv/bin/python -W ignore -c "import sys;sys.path.insert(0,'.');from probe import journey;r=journey();print('ok' if r['ok'] else f\"{r['path']} {r['status']}\")" 2>/dev/null)
[ "$j" = ok ] && ok "customer journey passes (checkout included)" || bad "customer journey fails: $j" "bash faults/reset.sh, then re-run"

# 5. API and web app
curl -s --max-time 5 localhost:8000/bench/latest >/dev/null && ok "API up on :8000" || bad "API down" "cd backend && DEMO_MODE=1 AUTO_PROBE=1 ../.venv/bin/uvicorn app:app --port 8000"
curl -s --max-time 5 localhost:5173/ >/dev/null && ok "web app up on :5173" || bad "web app down" "cd web && npm run dev -- --port 5173"

# 6. Gemini quota (one tiny call; free tier is ~20 requests/day per model)
g=$(cd backend && ../.venv/bin/python -W ignore -c "
import sys;sys.path.insert(0,'.')
import llm
from google.genai import types
try:
    llm.generate('preflight '+__import__('time').strftime('%H%M%S'), types.GenerateContentConfig()); print('ok', llm.MODEL)
except Exception as e: print('fail', llm.MODEL, str(e)[:60])" 2>/dev/null)
case "$g" in ok*) ok "Gemini answers (${g#ok })";; *) warn "Gemini not answering: ${g#fail }" "demo still works (checks decide); use a paid key or another GEMINI_MODEL for the AI part";; esac

# 7. laptop power
if command -v upower >/dev/null; then
  upower -i "$(upower -e | grep -m1 BAT)" 2>/dev/null | grep -q "state:.*discharging" && warn "laptop on battery" "plug in; sleep has interrupted runs before"
fi

echo; [ $fail -eq 0 ] && echo "READY for the demo." || echo "NOT READY: fix the FAIL lines above."
exit $fail
