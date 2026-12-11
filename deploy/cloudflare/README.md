# Static demo on Cloudflare Pages

The real web UI, with a Worker (`src/worker.js`) standing in for `backend/app.py`. It streams investigations
recorded by `export_demo.py`: every saved fault run through the real investigator in fixture mode (with and
without Gemini), the recorded live run, postmortems, Guard verdicts for the UI's examples, and the blind-test
results. The live cluster, fault injection, the probe and `/verify` need a cluster and say so.

```bash
cd backend && ../.venv/bin/python ../deploy/cloudflare/export_demo.py      # writes deploy/cloudflare/public/demo
cd ../web && VITE_API= npm run build && cp -r dist/* ../deploy/cloudflare/public/
cd ../deploy/cloudflare && cp src/worker.js public/_worker.js            # Pages runs it in front of the assets
npx wrangler pages deploy public --project-name traceproof-demo --branch main
```

AI recordings exist for F01, F03 and F05; the Gemini free-tier quota ran out while recording the rest, so for
those faults the AI toggle plays the code-only investigation and says so.
