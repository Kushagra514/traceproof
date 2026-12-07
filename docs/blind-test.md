# Blind test: faults we had never seen (round 1)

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
- Round 2: add general checks for the 4 gap kinds, freeze again, and test on a *new* blind set. Re-scoring this set after fixing it would be grading our own homework again.
- With Gemini on (`--ai`): not run yet, pending quota.
