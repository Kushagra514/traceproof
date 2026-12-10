# Blind fault set B01–B24 (B25–B26 written, not run)

Written on 2026-12-07 by an independent fault author (an AI agent run separately from the TraceProof developers), for a blind test of TraceProof.

## Blindness rules followed
- Did not read anything under `backend/`, `bench/`, `docs/`, `fixtures/` (other than writing `fixtures/blind/`), `faults/F*.sh`, `faults/faults.yaml`, `faults/variants*`, `README.md`, the project brief or `contract.md`. Never opened `faults/sealed/`.
- Read only `cluster/online-boutique.yaml`, `faults/reset.sh`, and the live cluster through kubectl.
- Ran the snapshot command (`python -m collect.bundle`) without reading its code or output.
- Picked faults for realism (common Kubernetes incident causes), not for how easy or hard they would be for any tool.
- Ground truth in `faults/blind.yaml` records what was actually observed after each injection, written before any scoring.

## How each fault was run
1. Delete objects labelled `traceproof-blind=1`, run `faults/reset.sh`, delete labelled objects again, wait 45 s.
2. Run `BNN.sh` (decoy scripts include their own 120 s wait before the harmless change).
3. Wait ~100 s, then record `kubectl get pods`, HTTP codes for `/`, `/cart`, `/product/OLJCESPC7Z`, an add-to-cart POST and a checkout POST.
4. Save `fixtures/blind/BNN.json.gz` with `collect.bundle`.

Run notes: B01–B12 ran 01:22–02:03 and B13–B26 ran 10:28 onward on 2026-12-07 (the first batch stalled after B12). The localhost:8080 port-forward had died by the second session and was restarted (svc/frontend, restarted before each observation). The host suspended once during B24's 120 s wait; that attempt was thrown away and B24 was re-run from a clean reset. B25/B26 were added after B10–B12 showed that Service/NetworkPolicy changes stay hidden while clients keep their existing gRPC connections: they repeat the change and then routinely restart the client. **B25 and B26 were written but NOT run** (the tool-permission check kept failing at the end of the session), so they have no fixture and no entry in `blind.yaml`. Run and record them before using them.

Every new object a script creates carries the label `traceproof-blind=1`. Some scripts set the Deployment's rollout strategy (Recreate, or maxSurge=0/maxUnavailable=1) in the same change; this is recorded in the script comment and in `blind.yaml`.
