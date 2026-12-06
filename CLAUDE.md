# TraceProof: build brief

Drop this file in the repo root as `CLAUDE.md` (Claude Code reads it automatically) and upload it to the ChatGPT Project. It is the single source of truth for what we build in 48 hours.

## One sentence
TraceProof tells the on-call engineer which microservice broke in a Kubernetes app, and shows the trace, log line, event and config change that prove it. Gemini proposes; deterministic checks decide; a human approves any change.

## Hard rules (never break these)
1. **Gemini never sets a label.** Labels (`confirmed`, `ruled_out`, `inconclusive`, `not_checked`) come only from check functions in `backend/checks/`. Gemini chooses which checks to run and writes the summary.
2. **Every claim has evidence IDs.** The final summary is JSON-schema output; a validator removes any claim without at least one evidence ID and shows it as `not_checked`.
3. **Read-only investigator.** All investigation kubectl calls go through `collect/kube.py`, which uses a kubeconfig for the `traceproof-reader` ServiceAccount (built-in `view` role) and an allowlist of verbs: `get`, `describe`, `logs`, `events`, `rollout history`, `top`. Anything else raises.
4. **Writes only through `/approve`.** Remediation is dry-run first (`--dry-run=server`), shown as a diff, and executed with a separate admin kubeconfig only after a human clicks Approve. Every proposal and decision goes to `audit.log`.
5. **Redact before Gemini.** `redact.py` strips tokens, keys, emails and IPs; the UI shows how many items were redacted.
6. **Gemini sees a brief, not raw logs.** Target under 4 KB: time window, per-service error table, top drain3 log templates with counts, changes in window, deepest failing span path.
7. **Record everything.** Each investigation's events are written to `runs/<id>.jsonl`; replay mode plays them back through the same UI.
8. **Never tune a check to fit a benchmark answer.** Fix real bugs only, then re-run the fault.

## Team
- **Kushagra** (backend): collectors, narrowing, checks, Gemini loop, API, approval gate, postmortem. Works in `backend/`.
- **Bharath** (cluster + UI): kind cluster, Jaeger, faults, fixtures, benchmark runs, the whole `web/` app. Works in `cluster/`, `faults/`, `bench/`, `web/`.
- **Kaushik** does not write product code. He builds a casebook of real incidents and a **sealed set of 3 faults** under `faults/sealed/` that the developers must not open before the M5 judge test. Never read or modify `faults/sealed/`.

## Install, don't write
Before writing anything non-trivial, check this list and use the library instead.
- Cluster: kind, Online Boutique v0.10.7 (`release/kubernetes-manifests.yaml`, applied as-is), metrics-server (with `--kubelet-insecure-tls`).
- Traces: Jaeger v2 all-in-one; services export OTLP to `jaeger:4317` (`ENABLE_TRACING=1`, `COLLECTOR_SERVICE_ADDR=jaeger:4317`); query API on `:16686`. No OTel Collector unless there is spare time.
- Ready-made Kubernetes rules: `k8sgpt analyze --output=json --filter=Pod,Service,Deployment` **without** `--explain` (no LLM call). Parse it in `collect/k8sgpt.py` as one evidence source. Verify the flags on the installed version.
- Cluster reads: `kubectl ... -o json` via `collect/kube.py` for checks (the command string is the citation); the `kubernetes` Python client's `watch` for the change ledger.
- Logs: `drain3` for template mining.
- Backend: Python 3.11+, FastAPI, `sse-starlette` (or `fastapi.sse` if the installed FastAPI has it), SQLite, `google-genai`, Pydantic, `pytest`.
- AI: current Gemini Flash model; pin the exact id in `.env` as `GEMINI_MODEL`. Function calling for checks, Pydantic JSON schema for the final summary. Cache by input hash; exponential backoff on 429; log `usage_metadata` tokens per call.
- Frontend: Vite React-TS template, Tailwind, shadcn/ui (Card, Badge, Sheet, Tabs, Button, Sonner), `@xyflow/react` + `@dagrejs/dagre` (start from React Flow's dagre layout and "animating edges" examples), `vis-timeline` + `vis-data` (own small wrapper; `react-vis-timeline` does not support React 19) for swimlanes, `react-diff-viewer-continued` for revision diffs, Recharts, `motion`. Dark theme, designed for a 1920×1080 screen share.
- Baseline B4 (optional): HolmesGPT with `--model=gemini/<model>` and `GEMINI_API_KEY`.
- Postmortem: headings from Google's SRE book example postmortem.
- Not now: kagent, Google ADK, Prometheus/Grafana, Chaos Mesh (Round 3).

## Repo layout
```
cluster/    kind.yaml, jaeger.yaml, setup.sh, reader-kubeconfig.sh
faults/     F01.sh … F12.sh, reset.sh, faults.yaml (ground truth: service, kind, expected check)
faults/sealed/  Kaushik's held-out faults; do not open
backend/
  app.py            FastAPI: POST /investigate, GET /stream/{id}, POST /approve/{id}, GET /topology/stream, POST /inject/{fault} (demo mode only)
  collect/kube.py   allowlisted kubectl runner -> {id, cmd, stdout, ts}
  collect/jaeger.py services, error traces, span trees
  collect/changes.py ledger: snapshot Deployments/Services/ConfigMaps every 5 s, diff, plus ReplicaSet revision diffs
  collect/logs.py   kubectl logs + drain3 templates
  collect/k8sgpt.py k8sgpt analyze JSON (no AI) -> findings with their command
  collect/bundle.py everything for a time window in one JSON (used to save fixtures)
  narrow.py         per-service error rate, first-error time, deepest failing span, changes in [first_error-10m, now]
  checks/*.py       one function per fault class, returns CheckResult(label, evidence[], cmd)
  agent.py          Gemini loop: brief -> <=5 hypotheses (each names a check) -> run checks -> <=3 rounds -> summary
  redact.py, probe.py (synthetic checks on / and /cart), replay.py, store.py
bench/      run.py, baselines/b1_one_prompt.py, baselines/b2_rule.py, score.py, results/
fixtures/   F01.json … F12.json (saved bundles), runs/*.jsonl
web/        the Incident Room, Scoreboard and Postmortem screens
```

## Faults (ground truth)
| ID | Service | Inject |
|---|---|---|
| F1 | cartservice | `kubectl set resources deploy/cartservice --limits=memory=32Mi` (OOMKilled) |
| F2 | emailservice | patch container command to `["python","-c","import sys;sys.exit(1)"]` (CrashLoopBackOff) |
| F3 | currencyservice | `kubectl set resources deploy/currencyservice --limits=cpu=10m` (throttled) |
| F4 | paymentservice | `kubectl scale deploy/paymentservice --replicas=0` |
| F5 | shippingservice | `kubectl patch svc shippingservice -p '{"spec":{"selector":{"app":"shippingservice-x"}}}'` |
| F6 | redis-cart | `kubectl scale deploy/redis-cart --replicas=0` |
| F7 | frontend | `kubectl set env deploy/frontend PRODUCT_CATALOG_SERVICE_ADDR=productcatalogservice:3551` |
| F8 | cartservice | `kubectl set env deploy/cartservice REDIS_ADDR=redis-cartt:6379` |
| F9 | recommendationservice | `kubectl set env deploy/recommendationservice PRODUCT_CATALOG_SERVICE_ADDR=productcatalogservice-x:3550` |
| F10 | adservice | `kubectl set image deploy/adservice server=<registry>/adservice:v0.0.0-bad` |
| F11 | currencyservice | patch readinessProbe port to 9999 |
| F12 | (decoy) | `kubectl rollout restart deploy/paymentservice` 2–3 min into F8; must be ruled out |

Notes: container names are `server` (`redis` in redis-cart). F10/F11 leave the old pod serving (stuck rollout, no outage) unless old pods are deleted; decide and record which before benchmarking. Verify on Day 1 which services emit spans.

## Event contract (SSE, one JSON object per line)
Types: `topology`, `alert`, `stage`, `change`, `k8s_event`, `hypothesis`, `check_result`, `verdict`, `fix_proposed`, `fix_decision`, `usage`.
```json
{"type":"hypothesis","id":"h1","ts":"07:41:40","text":"cartservice REDIS_ADDR changed to a host that doesn't exist","rank":1,"service":"cartservice","check":"env_diff"}
{"type":"check_result","hypothesis":"h1","ts":"07:41:52","label":"confirmed","evidence":[{"id":"e7","cmd":"kubectl rollout history deploy/cartservice --revision=2","excerpt":"REDIS_ADDR: redis-cartt:6379","highlight":"redis-cartt"}]}
{"type":"verdict","ts":"07:42:04","cause":"h1","summary":"...","claims":[{"text":"...","evidence":["e7","e3"]}]}
{"type":"topology","nodes":[{"id":"cartservice","state":"cause","err":0.94,"p95_ms":6001,"ready":"1/1"}],"edges":[{"s":"frontend","t":"cartservice","rps":4.1,"err":0.9}]}
```
Node `state`: `ok` | `symptom` | `cause` | `down`.

## Benchmark
Systems: TraceProof, B1 (one Gemini prompt over raw logs), B2 (highest error rate = cause), B3 (human with kubectl + Jaeger, timed, fault picked blind), B4 (HolmesGPT on the same Gemini model, if time allows). Kaushik's sealed set is scored and shown separately.
Metrics: AC@1, AC@3, minutes to correct diagnosis, tokens and ₹ per incident, share of claims with re-runnable citation, unapproved changes (must be 0), decoy fooled (yes/no). Every number shown anywhere must come from `bench/results/*.json`.

## Definition of done per phase
- P0: everyone can break and diagnose F8 by hand; contract frozen.
- P1: F8 injects and resets; `collect.bundle` prints one JSON with spans, events, templates and the env diff.
- P2: without Gemini, checks confirm the right cause on at least 10 of 12 fixtures (pytest green).
- P3: inject F8 in a terminal, the UI reaches the Cause card with the diff in under 90 s.
- P4: Kaushik injects a sealed fault; it reaches the right cause, the fix dry-runs, Approve turns the map green (or the miss is recorded).
- P5: scoreboard numbers match `results.json`; backup video recorded; feature freeze.
- P6: three timed run-throughs under 8 minutes.
