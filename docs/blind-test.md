# Blind test: faults we had never seen

Four rounds. Each time: freeze the code, have an independent author who can't see it write 24 **new** faults, score once, then add general checks for the gaps. Rounds 2 and 3 are at the end.

## Both rounds at a glance
| | Round 1 | Round 2 | Round 3 | Round 4 |
|---|---|---|---|---|
| Right overall | 15 / 24 | 16 / 24 | 17 / 24 | 15 / 24 |
| Real faults found | 9 / 18 (50%) | 12 / 19 (63%) | 13 / 18 (72%) | 10 / 17 (59%) |
| Said "not sure" | 9 | 7 | 5 | 7 |
| Named the wrong service | **0** | **0** | **0** | **0** |
| False alarms | 0 / 6 | 1 / 5 | 0 / 6 | **0 / 7** |
| Latent faults correctly named as risks | n/a | n/a | 2 | 2 |
| Real outages labelled "risk" | n/a | n/a | 8 | **1** |
| Fooled by a decoy | 0 / 2 | 0 / 2 | 0 / 2 | 0 / 2 |
| B2 (highest error rate) right | 2 / 24 | 1 / 24 | 5 / 24 | 4 / 24 |

Across all 96 blind faults: **0 wrong services**, 1 false alarm, 0 decoys followed. The real-faults-found rate is not a straight line up: round 4's author deliberately avoided textbook mechanisms, and 6 of its 7 misses are in gap kinds we already knew about (below).

Round 1 re-scored with the round 2 code gives 20/24, but that is **not** a blind number (we wrote the checks after seeing those faults), so it is shown greyed out and never quoted as a result.

## With Gemini on (same blind faults, same frozen code)
`bench/blind_ai.py` runs the full Gemini loop on each round's frozen code (a separate checkout of its tag), on `gemini-3.5-flash-lite` (the `flash` free tier allows 20 requests a day). Results: `bench/results/blind-r{1,2,3}-ai.json`.

| | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| Right (Gemini + checks) | 15 / 24 | 16 / 24 | 17 / 24 |
| Right (checks only) | 15 / 24 | 16 / 24 | 17 / 24 |
| Wrong service | 0 | 0 | 0 |
| Gemini's own guess found the cause | 7 of 9 named | 8 of 13 | 7 of 15 |
| Avg tokens per incident | ~2,360 | ~2,510 | ~2,850 |

The answers are **identical to checks-only on all 72 faults**. That is by design: Gemini only chooses which checks to run and writes the summary, and code sets every label. Gemini's guesses found the cause directly in 22 of 37 cases; the code sweep (run every check) caught the rest. Gemini never made an answer wrong, but it also never found something the checks couldn't. Honest pitch line: *accuracy comes from the checks; Gemini makes the investigation faster to read, never less correct.* Gemini didn't answer on 2 faults (B15, B21); the code sweep covered those too.

# Round 1

Every number here comes from `bench/results/blind-r1.json`. Re-run with:
`cd backend && ../.venv/bin/python ../bench/blind.py --round 1`

## How we kept it honest
1. **Code frozen first.** The detection code was tagged `blind-freeze-1` (commit 52bbde9) before any blind fault existed. `git diff blind-freeze-1 -- backend/checks` is empty: nothing was changed after seeing the faults.
2. **Someone else wrote the faults.** An independent author wrote them and was not allowed to read the detection code, our old faults or our docs. Faults were picked for realism (common causes in public Kubernetes troubleshooting guides and postmortems), not to be easy or hard for us.
3. **Broken on the real cluster.** Each fault was injected into the live shop, checked with real customer requests (home, cart, product page, add-to-cart, checkout), saved as a snapshot, then reset.
4. **Answers written before scoring.** `faults/blind.yaml` records what *actually* happened, not what was intended. Four changes that were meant to break something didn't, so they are marked "nothing broke".
5. **Four outcomes, not one.** Right, "not sure" (says it doesn't know), wrong service, or false alarm. Saying "not sure" counts very differently from blaming the wrong team.

## The set: 24 faults, 9 kinds, 11 services
Resources (memory 64Gi → Pending, ResourceQuota, LimitRange), configuration (latency flag, wrong port, missing Secret), networking (wrong service name, targetPort, NetworkPolicy, deleted Service), images (registry typo, missing tag), probes (bad liveness path, too-aggressive liveness, wrong readiness), scaling (impossible nodeSelector, replicas 0), dependencies (Redis out of memory, Redis password), 2 harmless changes and 2 decoys. 18 broke something, 6 broke nothing.

## Results
| | TraceProof (checks only) | B2: highest error rate |
|---|---|---|
| Right overall | **15 / 24** | 2 / 24 |
| Real faults found | **9 / 18** | 2 / 18 |
| Said "not sure" | 9 | 0 |
| **Named the wrong service** | **0** | 16 |
| **False alarms** (6 changes that broke nothing) | **0** | 6 |
| Fooled by a decoy | 0 / 2 | 0 / 2 |

Gemini was not used here (checks only), so these numbers don't depend on the model or its quota.

### Real faults by kind (TraceProof)
| Kind | Found | Kind | Found |
|---|---|---|---|
| Probes | 3 / 3 | Scaling | 1 / 2 |
| Images | 2 / 2 | Decoy cases | 1 / 2 (not fooled in either) |
| Networking | 1 / 1 | Configuration | 1 / 3 |
| Resources | 0 / 3 | Dependencies | 0 / 2 |

### What we missed, and why (all 9 were "not sure", none wrong)
- **Pod can't start or be created (4):** Pending on 64Gi memory, Pending on a nodeSelector no node has, ResourceQuota full, LimitRange refusal. None of our 9 checks looks at Pending pods or FailedCreate events.
- **Missing Secret (1):** CreateContainerConfigError. No check for it.
- **Slow, not failing (2):** a 3-second latency flag and a 5m CPU limit. Pages got slow but returned no errors, and our checks look for errors and crashes, not slowness.
- **Inside Redis (2):** Redis full, Redis password. The fault is in Redis's own settings, which our checks don't read. B2 got these two right only because the cart throws the most errors.

## What to say in the pitch (30 seconds)
"We didn't want a score on our own homework. So we froze our code, had someone who never saw it write 24 new failures across 9 kinds, and broke the real cluster with each one. TraceProof found 9 of the 18 real faults. The other 9 it said 'not sure'. It **never blamed the wrong service** and raised **zero false alarms** on the 6 harmless changes. A simple error-rate dashboard got 2 right, blamed the wrong service 16 times and raised 6 false alarms. In an incident, a wrong answer sends a team chasing the wrong thing, which is worse than no answer. When TraceProof doesn't know, it says so."

If asked "only 50%?": "On faults built for us it's 12/12; on blind ones it's half, and every miss is an honest 'not sure', not a wrong one. The misses are 4 clear gaps (pods that can't start, missing Secrets, slowness, Redis internals), and each one is one new check, not a redesign."

## Not yet done
- B25 and B26 (connection-reset versions of the targetPort and NetworkPolicy faults) were written but not run.
- With Gemini on (`--ai`): not run yet, pending quota.

# Round 2

Every number here comes from `bench/results/blind-r2.json`. Re-run with:
`cd backend && ../.venv/bin/python ../bench/blind.py --round 2 --tag blind-freeze-2`

## What changed between rounds
We added three **general** checks built only from standard Kubernetes status fields, not from round 1's specific faults:
- `cannot_schedule`: a pod is Pending because no node can take it.
- `cannot_create`: Kubernetes refuses to create pods (quota, LimitRange).
- `config_error`: a container can't start from its settings (missing Secret or ConfigMap, bad security settings).

Then we froze the code at `blind-freeze-2` (commit e62c834). A **new** independent author, who could not read our code, round 1's faults or our docs, wrote 24 fresh faults (`faults/blind2/`, truth in `faults/blind2.yaml`). `git diff blind-freeze-2 -- backend/checks backend/diagnose.py backend/narrow.py backend/collect` was empty when we scored.

## Results
| | TraceProof (checks only) | B2: highest error rate |
|---|---|---|
| Right overall | **16 / 24** | 1 / 24 |
| Real faults found | **12 / 19** | 1 / 19 |
| Said "not sure" | 7 | 0 |
| **Named the wrong service** | **0** | 18 |
| **False alarms** (5 changes that broke nothing) | 1 | 5 |
| Fooled by a decoy | 0 / 2 | 0 / 2 |

### Did the new checks work on faults they had never seen?
Yes, on 4 new faults: a 32-core CPU request (`cannot_schedule`), a quota one pod too small (`cannot_create`), a missing Secret (`config_error`) and a root user under `runAsNonRoot` (`config_error`, a case we never wrote a test for). Resources went from 0/3 in round 1 to 3/3.

### The one false alarm (R17)
A currencyservice rollout asked for a node label no node has. The new pod sat Pending, but the old pod kept serving, so users saw nothing. `cannot_schedule` named currencyservice. The author listed currencyservice as a fair answer, but our scoring rule (written before the round) says naming anything when users were not affected is a false alarm, so we count it as one. In practice it is a real stuck rollout worth telling someone about; it is not an outage.

### What we missed (all 7 were "not sure", none wrong)
- **Port and traffic rules (3):** Service targetPort changed, Service port changed, a NetworkPolicy blocking checkout → cart. Every pod is healthy and has endpoints, so none of our checks fires. New gap: round 1 had only one networking fault.
- **Wrong image that runs fine (1):** shippingservice running the payment image. The pod is healthy; only the callers' "Unimplemented" errors show it.
- **Slow, not failing (1):** a 3-second latency flag. Same known gap as round 1.
- **Inside Redis (2):** maxmemory and requirepass. Same known gap as round 1.

## What to say in the pitch (30 seconds)
"We didn't want a score on our own homework. We froze our code and had someone who never saw it write 24 new failures. We found 50% of the real ones, said 'not sure' on the rest, and never blamed the wrong service. Then we did what an engineering team should do: added general checks for the gaps, froze the code again, and had a *different* author write 24 *new* failures. Real faults found went from 50% to 63%. Across 48 blind faults, TraceProof **never named the wrong service**, and raised one false alarm, a rollout stuck without hurting users. An error-rate dashboard got 3 of 48 right and blamed the wrong service 34 times."

If asked "why not 100%?": "Every miss is a 'not sure', never a wrong answer. The misses are clear kinds: port and traffic rules, slowness without errors, settings inside Redis. Each is a new check, and the same freeze-and-test loop will measure it honestly."

## After round 2: two more general checks (NOT blind yet)
- `port_mismatch`: the Service's targetPort isn't a port its pods declare, or **every** caller dials a port the Service doesn't expose. If callers disagree among themselves, the odd caller's own setting is wrong, so the Service is not blamed.
- `policy_blocks`: a NetworkPolicy on the service's pods lets in only some pods, and a known caller isn't one of them. Snapshots now also save NetworkPolicies; older snapshots (including R10) don't have them, so this check says "not checked" there.

Re-scored with this code (greyed out on the Scoreboard, never quoted as blind): round 2 is 18/24 (R09, R11 now found), round 1 is 19/24. Round 1's B10 is now a **false alarm**: the cart Service's targetPort really was wrong, but existing connections kept working so users saw nothing. As with R17, TraceProof reports a real but not-yet-hurting misconfiguration as the cause. We count it against us rather than tune the check. The proper fix is to show "latent risk" apart from "cause of this outage". A round 3 blind set is needed to measure these checks honestly.

## Outage cause vs latent risk (added after round 2)
B10 and R17 were real mistakes that hurt nobody yet. A snapshot of pods, Services and logs can't tell those apart from real outages: B10 (harmless) and R09 (outage) look the same, and so do R17 and B14. So the split uses the one direct signal, the **customer probe** (loads `/` and `/cart`):
- probe fails → **ROOT CAUSE** of an outage (red card)
- probe loads fine → **RISK · NO OUTAGE SEEN** (amber card): still named, with the fix proposed, but nobody is told the shop is down
- no probe result → as before

Live check: changing the cart Service's targetPort (the B10 mistake) while the shop loads gives cartservice as a **risk**.
Scoring rule, fixed now before any snapshot has probe data: naming a service as a *risk* when nothing broke is `risk_flagged`, not a false alarm. A real outage labelled as a risk is counted as `outage_called_risk`. Snapshots now save the probe result, so this is measurable from round 3 on. Older snapshots have no probe data, so none of the blind numbers above change.
Limit: the probe only loads `/` and `/cart`, so a broken page section (R09's recommendations) would be filed as a risk.

## Round 2 not yet done
- With Gemini on (`--ai`): not run yet, pending quota.
- `faults/reset.sh` does not undo R11 (the Service port change): re-applying the manifest fails with a duplicate port name. Restore it by hand first: `kubectl patch svc checkoutservice --type=json -p '[{"op":"replace","path":"/spec/ports/0/port","value":5050}]'`.
- Kaushik's sealed set is still to run.

# Round 3

Every number here comes from `bench/results/blind-r3.json`. Re-run with:
`cd backend && ../.venv/bin/python ../bench/blind.py --round 3 --tag blind-freeze-3`

Code frozen at `blind-freeze-3` (commit 9d6d4ca), after adding `port_mismatch`, `policy_blocks` and the outage-vs-risk split. A third independent author wrote T01–T24 (`faults/blind3/`, truth in `faults/blind3.yaml`). `git diff blind-freeze-3 -- backend/` was empty when scored. Snapshots in this round record the customer page check, so the outage-vs-risk split is measured for the first time.

## Results
| | TraceProof (checks only) | B2: highest error rate |
|---|---|---|
| Right overall | **17 / 24** | 5 / 24 |
| Real faults found | **13 / 18** | 5 / 18 |
| Said "not sure" | 5 | 0 |
| **Named the wrong service** | **0** | 13 |
| **False alarms** (6 changes customers didn't notice) | **0** (2 named as risks) | 6 |
| Fooled by a decoy | 0 / 2 | 0 / 2 |

Wins from checks added after round 2, on faults they never saw: T08 (Service targetPort, `port_mismatch`), and the startup checks again on T01 (LimitRange), T05 (missing Secret), T11 (runAsNonRoot), T15 (nodeSelector).

## What to say in the pitch now (30 seconds)
"We didn't want a score on our own homework. Four times we froze the code and had a new author, who never saw it, write 24 failures we'd never seen: 96 in all. TraceProof found 44 of the 72 real ones and, across all 96, **never named the wrong service**; when it doesn't know, it says 'not sure'. An error-rate dashboard got 12 of 96 right and blamed the wrong service 60 times. The misses are known kinds we can list: settings inside Redis, slowness without errors, DNS and host overrides, and a wrong image that still runs."

## Outage vs risk: half right, and the misses are one-sided
- **Right on both latent faults:** T04 (new emailservice pod crash-looping while the old one serves) and T17 (frontend rollout stuck on anti-affinity) were named as **risks**, not alarms. Under round 2's rules both would have been false alarms.
- **Wrong on 8 real outages:** T03, T05, T06, T08, T14, T15, T23, T24 were labelled "risk · no outage seen", though the service named was right in every one. The page check only loads `/` and `/cart`. Checkout failures (T05, T06, T08, T15, T24), a missing ad block (T03, T14) and slow pages (T23) all pass it.
- So right now, "risk" means "the home and cart pages work", not "nobody is hurt". Fix (round 4): the page check must also load a product page, add to cart and check out, and a service with **zero available pods** should never be called a risk, whatever the page check says.

## Fix after round 3 (NOT blind yet)
1. **A service with no serving pods is never a "risk".** If the named service has zero available pods, whatever calls it is failing.
2. **The probe now walks the whole customer journey once per investigation:** home, a product page, add to cart, cart, checkout (the shop's own demo card on the local test shop).

Re-scored on round 3 (`blind-r3-rescore.json`, not blind): real outages called "risk" drop from **8 to 3**, and both latent faults stay correctly flagged as risks. The 3 left (T06, T08, T23) had serving pods. Their snapshots only hold the old `/`+`/cart` probe, so rule 2 can't be replayed on them. Live, T06 (checkout's shipping port typo) is now a **cause** (checkout returns 500), and the cart Service port mistake is still a **risk** (journey completes). T23 (slow but no errors) would still be called a risk: slowness isn't measured yet.

Found while testing: the read-only access token (24 h) had expired, and env_diff turned the failed read into "ruled out". Now a failed read is "not checked", and an investigation stops with "cannot read the cluster" instead of guessing. Renew with `cluster/reader-kubeconfig.sh`.

## What we missed (all 5 "not sure", none wrong)
- **DNS and host overrides (2):** T07 (stale hostAliases in frontend), T09 (cartservice with a broken DNS server). New kind.
- **Wrong image that runs fine (1):** T10, same gap as R13.
- **Inside Redis (2):** T18 (requirepass), T19 (read-only snapshot dir). Same gap as rounds 1 and 2.

## Notes from the fault author
- The laptop suspended twice. T11 was re-run from clean after the first suspend; the second fell between two faults.
- This author found kindnet does **not** enforce NetworkPolicy, so there is no NetworkPolicy fault this round (round 2's author reported the opposite; unresolved).

# Round 4

Every number here comes from `bench/results/blind-r4.json`. Re-run with:
`cd backend && ../.venv/bin/python ../bench/blind.py --round 4 --tag blind-freeze-4`

Code frozen at `blind-freeze-4` (commit 12cc939), after the risk-label fix (no serving pods = outage; probe walks the full customer journey). A fourth independent author wrote U01–U24 (`faults/blind4/`, truth in `faults/blind4.yaml`), choosing less textbook mechanisms and about 3 latent faults on purpose. When scored, the only change under `backend/` since the tag was one line adding Gemini results to the Scoreboard API (display only; no check, narrowing or diagnosis code changed). The author checked the system log before each snapshot: no laptop suspend fell inside any fault.

## Results
| | TraceProof (checks only) | B2: highest error rate |
|---|---|---|
| Right overall | **15 / 24** | 4 / 24 |
| Real faults found | **10 / 17** | 4 / 17 |
| Said "not sure" | 7 | 0 |
| **Named the wrong service** | **0** | 13 |
| **False alarms** (7 changes customers didn't notice) | **0** (2 named as risks) | 7 |
| Fooled by a decoy | 0 / 2 | 0 / 2 |

## The risk-label fix, measured blind
- Both latent faults that were caught are named as **risks**, not alarms: U07 (checkout's email address wrong: orders work, confirmation emails fail) and U14 (recommendation rollout stuck on a missing ConfigMap, old pod serving). The third latent fault (U23, a PodDisruptionBudget that blocks node drains) was correctly left alone.
- Real outages labelled "risk": **1** (round 3 had 8). U22: frontend's liveness probe on the wrong port, so the pod flaps and is down about half the time. The journey probe goes through a port-forward that hits the pod directly, so it saw every page load. A probe through the Service (what customers use) would have caught it.

## What we missed (all 7 "not sure", none wrong)
- **Inside Redis (2):** U04 (password on, cart not given it), U17 (maxmemory with noeviction). Known since round 1.
- **DNS and host overrides (2):** U03 (stale hostAliases in frontend), U15 (recommendationservice with only 8.8.8.8 as DNS). Known since round 3.
- **Slowness without errors (1):** U05 (3 s latency flag). Known since round 1.
- **Wrong image that runs fine (1):** U18 (payment pod running the shipping image). Known since round 2.
- **Bad address in a ConfigMap (1):** U20 (checkout's currency address moved into a ConfigMap, pointing at a host that doesn't exist). New: `env_diff` compares literal env values between revisions and doesn't resolve values that come from a ConfigMap.
- Both decoys (U05, U18) were in gap kinds, so TraceProof said "not sure" rather than following the decoy.

## With Gemini on
Not measured yet: the `flash-lite` free-tier daily limit ran out after 4 of 24 faults, and the script refuses to save a run where Gemini mostly didn't answer. Re-run when quota resets: `GEMINI_MODEL=gemini-3.5-flash-lite .venv/bin/python bench/blind_ai.py --round 4 --code <checkout of blind-freeze-4>`.

## Notes from the fault author
- U05 was re-run once (a wait overshot); no snapshot from the first attempt was used. U06 was meant to OOM but didn't, and was recorded as no_effect.
- The author's session automatically included the project brief (CLAUDE.md), which lists our 12 original faults (F1–F12). The author says they used it only to avoid those mechanisms. The brief does not contain any detection code. The same brief was very likely visible to the round 1–3 authors too.
