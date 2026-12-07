# Why TraceProof (answers for the judges)

## The industry problem, in numbers (cite the source if you show them)
- Most incidents start with a change. A Kubernetes vendor (Komodor, 2025) reports 79% of production issues follow a recent change; Uptime Institute ties configuration/change mistakes to 62% of major software outages. Both are surveys by companies in the field, so say "reports say", not "it is proven".
- Engineers do not trust AI answers yet: in a 2026 survey of 200 SRE leaders, 0% were "very confident" in AI (Lightrun); 59% want near-perfect accuracy before adopting (NeuBird, 2026). Checking an AI's work is called the "verification tax".
- In the same NeuBird survey, alert overload is the number one on-call pain, and 78% had an incident no alert caught.

## What TraceProof does about each
| Problem | TraceProof |
|---|---|
| Changes cause most incidents | Starts from "what changed?"; **Guard** blocks a bad change in a command, a YAML file or a pull request before it ships |
| Nobody trusts AI answers | Code sets every label; every claim cites a command; **Verify now** re-runs it live in one click; **Proven by the fix** shows cause and effect |
| Alert storms | **Many signals → one cause**: every error signal sorted into cause, symptoms (services that call it) and unrelated |
| No alert fired | **Auto-detect**: a probe loads the shop like a customer and starts the investigation by itself |
| AI that guesses | 0 false alarms on 3 shops where nothing was broken; says "no cause" instead |
| "Does it work on faults you didn't build for?" | **Blind test, two rounds** (docs/blind-test.md): 48 faults written by independent authors who never saw the code, each round after a code freeze. Real faults found: 50% in round 1, **63% in round 2** after adding general checks for round 1's gaps. **0 wrong services in 48**; 1 false alarm (a stuck rollout that didn't hurt users). An error-rate rule: 3/48 right, 34 wrong |

## "Why not just use Google's Gemini Cloud Assist investigations?"
Cloud Assist is Google's own root-cause helper for GKE and gives a *probable* cause from Google's telemetry and knowledge. Say:
1. **We complement it, we don't compete.** TraceProof also uses Gemini, and could hand its evidence to Cloud Assist or a support case.
2. **Confirmed, not probable.** Our labels come from deterministic checks, every claim has a re-runnable command, and the fix is the final test (proven by the fix).
3. **Prevention.** Guard stops the same bad change in a pull request; an investigator alone cannot.
4. **Any cluster.** Kind, GKE or another cloud; the investigator needs only a read-only account.
Do not claim we are more accurate than Cloud Assist: we have not measured it.

## Limits to say out loud
9 checks cover common faults, not everything. Our test shop is a demo app. Only 7 of 11 services send traces. On our own 12 faults it is 12/12; on blind faults it found 9 of 18 real ones in round 1 and 12 of 19 in round 2 (the rest "not sure", none wrong). Known gaps: Service port and NetworkPolicy mistakes when pods are healthy, a wrong image that still runs, slowness without errors, and settings inside Redis. Kaushik's sealed set is still to run.
