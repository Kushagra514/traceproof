# TraceProof

Tells the on-call engineer which Kubernetes microservice broke, and shows the trace, log line and event that prove it. Gemini proposes causes; plain code checks them; a human approves any fix.

Team: Kushagra Tewari, Bharath M (build), Kaushik Sathyanaryana (incident research). CODERED'26, Track 01 (Niveus), PS 02.

## Start here (Linux or Mac)
```bash
git clone <this repo> && cd traceproof
scripts/doctor.sh          # what is missing on this machine?
scripts/setup-dev.sh       # Python venv, pip and npm libraries, creates .env
scripts/setup-cluster.sh   # kind cluster + shop + Jaeger + metrics-server (needs ~6 GB Docker memory)
```
Then put `GEMINI_API_KEY` and `GEMINI_MODEL` in `.env` (never commit it).

## Folders
| Folder | Owner | What |
|---|---|---|
| `cluster/` | Bharath | kind config, Jaeger, the shop manifest |
| `faults/` | Bharath | one script per fault (F1 to F12) and reset |
| `backend/` | Kushagra | collectors, checks, Gemini loop, API |
| `web/` | Bharath | Incident Room, scoreboard |
| `bench/` | Bharath | benchmark runner and scoring |
| `docs/` | everyone | `roadmap.html` and `grill-cards.html`: open in a browser |

Read `DEPENDENCIES.md` for what we install versus write, and `CLAUDE.md` for the build rules Claude Code follows.

## Working together
- `main` always works. Make a branch per task (`kushagra/checks`, `bharath/service-map`), open a pull request, the other person looks at it, then merge.
- Kushagra only edits `backend/`; Bharath only edits `cluster/`, `faults/`, `web/`, `bench/`. If you must touch the other's folder, ask first.
- Do not open `faults/sealed/` (Kaushik's held-out faults; it is git-ignored).


## Run it (after setup)
```bash
cd backend && DEMO_MODE=1 ../.venv/bin/uvicorn app:app --port 8000   # API
cd web && npm run dev                                                 # screen at http://localhost:5173
./scripts/preflight.sh                                                # before any demo: cluster, login, forwards, journey, API, web, Gemini
cd backend && ../.venv/bin/python -m pytest -q                        # tests (no cluster, no Gemini needed)
cd backend && ../.venv/bin/python ../bench/run.py                     # benchmark (needs Gemini quota for the AI rows)
```
Break the shop: `./faults/F08.sh`. Fix it: `./faults/reset.sh`. Read `docs/how-it-works.md` first and `docs/demo-script.md` before presenting.
Read-only investigator account: `./cluster/reader-kubeconfig.sh`. Everything you can change only through the Approve button.
