# Demo script (8 minutes). Practise it three times with a stopwatch.

Before you start (5 min earlier):
1. `kubectl get pods` shows everything Running. If not: `./faults/reset.sh`.
2. Port forwards: `./scripts/port-forwards.sh` (own terminal). API: `cd backend && AUTO_PROBE=1 DEMO_MODE=1 ../.venv/bin/uvicorn app:app --port 8000`
3. Web: `cd web && npm run dev`, open http://localhost:5173 on the big screen. Port-forward Jaeger and the frontend if you want to show them.
4. Run `./scripts/preflight.sh`. Every line must say ok (a Gemini warning is fine: the checks still decide). It renews the read-only login if it is old.
5. Open this file's "If something breaks" at the bottom in another tab.

## Minute 0-1: the problem (no screen needed)
"When an app on Kubernetes breaks, the on-call engineer sees a red alert and has to dig through logs, traces and changes. We built TraceProof: it says which service broke and shows the proof. Gemini suggests, our code decides, a human approves."

## Minute 1-2: show the healthy shop
Incident Room tab, mode "Live cluster", nothing running. Open the shop in another tab: it works.

## Minute 2-5: break it live
1. Point at the **LIVE** map (all green) and the **LIVE CHANGES** feed. In a terminal: `./faults/F08.sh` ("someone mistyped one setting on the cart service"). Within about 3 seconds the feed shows **RISKY** with the reason: "we caught the bad change before any customer saw an error."
2. Reload the shop: error 500. "Every pod still says Running. Kubernetes thinks it is fine."
3. Do not click anything: the **shop probe** chip turns red and the investigation **starts by itself** (about 40 s). Say: "No alert rule, no button: it noticed like a customer would." (Fallback: click **Investigate**, Live cluster.) Point at: the map (cart turns red, frontend amber), the hypotheses appearing, CONFIRMED on the env change, the cause card with the before/after diff (`redis-cart` to `redis-cartt`), the copy button on each proof command. Click **verify now** on the revision-2 line: it re-runs the command live and shows the typo is still there. Point at the **signals card**: "N error signals from M services, 1 root cause; the frontend only suffers because it calls the cart."
4. Point at the **ruled out** hypotheses: "Redis is fine. The payment restart is later than the first error, so it cannot be the cause." (Run `./faults/F12.sh` 2 minutes after F08 beforehand to show the decoy.)

## Optional wow moments (30 s each)
- **Guard on a pull request:** Guard tab, "YAML from a pull request (typo)": BLOCKED. Say: "the same check runs as a GitHub check on every pull request in deploy/."
- **Guard in a terminal:** run `./scripts/gk set env deploy/cartservice REDIS_ADDR=redis-cartt:6379`: BLOCKED, nothing applied. "Same engine, before the incident." (Or the Guard tab.)
- **Judge mode:** click **Surprise me** and let a judge watch. After about a minute the screen investigates, then a REVEAL card says what was injected and whether we were right. Start the **stopwatch** first if a teammate races it with kubectl.

## Minute 5-6: the safe fix
Show the proposed fix and its dry-run output. "Nothing has changed yet." Click **Approve & apply**. The map turns green and a green banner says **PROVEN BY THE FIX**: the errors stopped, so the cause is proven, not just correlated. Show `audit.log`. Point at the **INCIDENT CLOCK**: flagged, customers hit, detected, cause found, fixed, proven, each with its time.

## Minute 6-7: the proof it works
Scoreboard tab: "12 faults. Checks alone name the right service 12/12; a simple error-rate rule gets 3/12; one Gemini prompt over raw logs gets X/12." (Only read numbers that are on screen.) Say what Gemini adds: it chooses what to check and writes the summary; it cannot set a label.
Then point at the **BLIND TEST** box at the top: "That was our own homework. So we froze the code and had someone who never saw it write 24 new failures. It found half the real ones and said 'not sure' on the rest. We did that four times, each with a new author: 96 faults. It found 44 of the 72 real ones and, across all 96, **never blamed the wrong service**. The error-rate rule blamed the wrong service 60 times." (Script: docs/blind-test.md.)

## Minute 7-8: the postmortem and limits
Postmortem tab: draft built only from recorded evidence. Limits to say out loud: 12/12 on our faults; blind: 44 of 72 real faults over 4 rounds; the "risk" label called 8 real outages risks in round 3 and 1 in round 4 after the fix (misses are "not sure", never wrong; gaps: port/NetworkPolicy mistakes on healthy pods, slowness, Redis settings); only 7 of 11 services send traces so some evidence comes from logs and change history; cost numbers are tokens only until pricing is verified.

## If something breaks
- Gemini slow or quota exceeded: untick the Gemini box. The checks still name the cause (say so: "this is our fallback").
- Cluster broken or Docker down: mode **Replay recording** plays the saved F8 run, or **Saved fault** and pick F01..F12.
- Total failure: play the backup screen recording (record one before the meet).
