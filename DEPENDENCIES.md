# What we use, and what we write ourselves

Versions checked on 2026-12-06. "Install" means we call it, we do not copy its code.

## Installed on the machine (once)
| Tool | Used for | Linux | Mac |
|---|---|---|---|
| Docker | runs the cluster | docker engine | Docker Desktop, give it 6 GB+ memory |
| kind | Kubernetes in Docker | binary | `brew install kind` |
| kubectl | talk to the cluster | package | `brew install kubectl` |
| Python 3.11+ | backend | installed | `brew install python` |
| Node 20+ | web app | installed | `brew install node` |
| k8sgpt (optional) | ready-made Kubernetes rules, run without `--explain` | release `.deb` | `brew install k8sgpt` |

## Run on the cluster (applied by `scripts/setup-cluster.sh`)
| Software | Version | Where it comes from | Licence |
|---|---|---|---|
| Online Boutique (test shop) | v0.10.7 | `cluster/online-boutique.upstream.yaml`, copied from GoogleCloudPlatform/microservices-demo | Apache 2.0 |
| Jaeger (trace storage) | 2.23.0 | `cluster/jaeger.yaml` | Apache 2.0 |
| metrics-server | v0.9.1 | downloaded from its GitHub release | Apache 2.0 |

## Python (`backend/requirements.txt`)
google-genai 3.7.0 (Gemini), fastapi 0.165.2, uvicorn 0.55.0, sse-starlette 3.7.1 (live stream),
kubernetes 37.0.3 (watch for changes), pydantic 2.14.4, python-dotenv 1.2.4, drain3 0.9.11 (log templates), pytest 9.2.0.

## Web (`web/package.json`)
react 19.3.1, @xyflow/react 13.0.3 (service map), @dagrejs/dagre 3.1.4 (layout), vis-timeline 8.5.6 + vis-data 8.0.6 (timeline),
react-diff-viewer-continued 4.4.0 (diff view), recharts 3.11.3, motion 15.0.1, vite 8.4.1, tailwindcss 4.3.5.
shadcn/ui is added with its own command when the app is scaffolded (it copies components into the repo).

## Things the plan said that turned out wrong
- **`react-vis-timeline` does not work with React 19** (its React support stops at 16). We use `vis-timeline` directly with a small wrapper component (about 40 lines).
- **Online Boutique images are Intel/amd64 only** (checked with `docker buildx imagetools inspect`). Bharath has an M3 Pro (Apple silicon), so they run only through emulation: slower, and not tested yet. Fallback: Kushagra runs the cluster; Bharath builds the UI from saved replays.
- **Online Boutique has tracing switched off in its manifest.** `scripts/build_manifest.py` adds `ENABLE_TRACING`, `COLLECTOR_SERVICE_ADDR` and `OTEL_SERVICE_NAME` (without the last one every span is called `unknown_service`).
- **Only 7 of 11 services send traces** (checked 2026-12-06 on kind, Linux): frontend, checkoutservice, productcatalogservice, recommendationservice, emailservice, currencyservice, paymentservice. **cartservice, shippingservice and adservice send none**, and redis-cart is not traced. Calls seen: frontend to checkout, productcatalog, recommendation; checkout to email, productcatalog; recommendation to productcatalog. For F1, F5, F6, F8, F10 (cart, shipping, redis, ad) the evidence must come from logs, events and the change history, not traces.
- **Jaeger 2 query API is `/api/v3/...`** (for example `/api/v3/services`). The old `/api/services` returns 404.
- **F1 and F3 as written in the plan are rejected by Kubernetes**: the memory/CPU limit must not be below the request. The scripts also lower the request (`--requests=memory=16Mi`, `--requests=cpu=5m`).
- **`kubectl apply` does not undo a fault** (scale, added command, new env are not in the original file). `faults/reset.sh` deletes the shop's deployments and re-creates them, so every fault starts at revision 1 (about 50 s).
- **Throttling is not visible through kubectl** (no throttled-time counter). The CPU check uses: a pod at 80% or more of its own limit, or a rollout that cut the limit to half or less with an unhealthy new pod.
- **The Gemini model id is not pinned here.** Choose one current Flash model on Day 1 and put it in `.env`.

## What we actually write
| Part | Size |
|---|---|
| 12 fault scripts + reset | ~150 lines |
| Collectors (kubectl, Jaeger, change history, logs, k8sgpt) | ~500 lines |
| 7 checks + their tests | ~600 lines |
| Narrowing step | ~200 lines |
| Gemini loop, redaction, cache | ~300 lines |
| API (endpoints, replay, approval gate) | ~300 lines |
| Web screens that wire the libraries to our data | ~1,500 lines |
| Benchmark runner and scoring | ~400 lines |
