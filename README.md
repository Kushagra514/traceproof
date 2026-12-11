# TraceProof

**AI incident investigation for Kubernetes.** When a microservice shop breaks, TraceProof tells the on-call
engineer which service broke and shows the trace, log line, event or config change that proves it.
Gemini proposes causes; plain code checks them; a human approves any fix.

Hackathon build by Kushagra Tewari and Bharath M (build), with
Kaushik Sathyanaryana (incident research).

<p align="center"><img src="docs/incident-room.jpg" alt="Incident Room: TraceProof names cartservice as the root cause, with evidence, the config diff and an approved rollback" width="92%"></p>

**Live demo:** [TraceProof](https://traceproof-demo.garaj-car-care.workers.dev) replaying recorded investigations: the live recording, every saved fault, fix approval, postmortem, Change guard and the blind-test results. The live cluster is not part of the hosted demo ([how](deploy/cloudflare/README.md)).

## How it works
1. **Collect** (`backend/collect/`): read the cluster with `kubectl`, read-only; every command is saved so it can be re-run.
2. **Narrow** (`narrow.py`): shrink thousands of log lines to a brief: which services error, when it began, what changed.
3. **Redact** (`redact.py`): strip emails, IPs and keys before anything reaches the model.
4. **Propose** (`agent.py`): Gemini suggests "maybe X broke, run check Y", choosing only from a fixed list of checks.
5. **Check** (`checks/`): deterministic code runs the check and labels it *confirmed*, *ruled out* or *inconclusive*. The model never sets a label.
6. **Explain and fix** (`agent.py`, `remediate.py`): every sentence of the summary must cite evidence or it is dropped; a fix runs as a dry run first, then only after a human clicks Approve.

The investigator account is read-only, a change made *after* errors began is ruled out (decoy test), and
without Gemini the checks alone still name the cause. Details: [`docs/how-it-works.md`](docs/how-it-works.md),
[`docs/why-traceproof.md`](docs/why-traceproof.md).

## Results: a blind test on faults we had never seen
Four rounds; each time the code was frozen and an independent author who could not see it wrote 24 new faults
on Online Boutique. Full write-up: [`docs/blind-test.md`](docs/blind-test.md).

| | Round 1 | Round 2 | Round 3 | Round 4 |
|---|---|---|---|---|
| Right overall | 15 / 24 | 16 / 24 | 17 / 24 | 15 / 24 |
| Real faults found | 9 / 18 | 12 / 19 | 13 / 18 | 10 / 17 |
| Named the wrong service | **0** | **0** | **0** | **0** |
| False alarms | 0 / 6 | 1 / 5 | 0 / 6 | 0 / 7 |
| Baseline (highest error rate) right | 2 / 24 | 1 / 24 | 5 / 24 | 4 / 24 |

Across all 96 blind faults: **0 wrong services**, 1 false alarm, 0 decoys followed. When unsure, it says
"not sure" instead of guessing.

## Setup (Linux or Mac)
```bash
git clone https://github.com/Kushagra514/traceproof && cd traceproof
scripts/doctor.sh          # what is missing on this machine?
scripts/setup-dev.sh       # Python venv, pip and npm libraries, creates .env
scripts/setup-cluster.sh   # kind cluster + shop + Jaeger + metrics-server (needs ~6 GB Docker memory)
```
Then put `GEMINI_API_KEY` and `GEMINI_MODEL` in `.env` (never commit it).

## Layout
| Folder | What |
|---|---|
| `cluster/` | kind config, Jaeger, the shop manifest |
| `faults/` | one script per fault (F1 to F12), blind-test faults, reset |
| `backend/` | collectors, checks, Gemini loop, API |
| `web/` | Incident Room, change guard, blind-test results, postmortem |
| `bench/` | benchmark runner and scoring |
| `docs/` | how it works, why it matters, blind-test results |

`DEPENDENCIES.md` lists what we install versus write; `contract.md` is the event format between backend and web.

## Run it
```bash
cd backend && DEMO_MODE=1 ../.venv/bin/uvicorn app:app --port 8000   # API
cd web && npm run dev                                                 # screen at http://localhost:5173
./scripts/preflight.sh                                                # checks cluster, login, port forwards, API, web and Gemini
cd backend && ../.venv/bin/python -m pytest -q                        # tests (no cluster, no Gemini needed)
cd backend && ../.venv/bin/python ../bench/run.py                     # benchmark (needs Gemini quota for the AI rows)
```
Break the shop: `./faults/F08.sh`. Fix it: `./faults/reset.sh`.
Read-only investigator account: `./cluster/reader-kubeconfig.sh`. Everything you can change only through the Approve button.
