# blind4: independent fault set U01..U24

Ground truth: `faults/blind4.yaml`. Snapshots: `fixtures/blind4/UNN.json.gz`.

## Rules followed
- Blind author. Read only `cluster/online-boutique.yaml`, `faults/reset.sh` and live `kubectl` output. Did not read
  backend source (only ran `python -m collect.bundle`), bench/, docs/, web/, other fixtures, faults/*.yaml,
  faults/F*.sh, faults/blind*/, faults/variants*, faults/sealed/ or README. Did not run TraceProof or any scoring.
- Faults chosen for realism (common production Kubernetes failure patterns), spread over resources, configuration
  (env, Secret, ConfigMap), networking (Service port, hostAliases, dnsPolicy), image/deployment (wrong tag, wrong
  image, securityContext), probes, scaling/availability (cordon, quota, PDB), Redis dependency, 3 harmless changes,
  2 decoys and latent misconfigurations. IDs are shuffled so category does not follow from the ID.
- Where an outage was intended, the script sets Recreate or maxSurge=0/maxUnavailable=1 (stated in the script comment).
- Per fault, strictly in order: clean reset (reset.sh + delete objects labelled `traceproof-blind=1` + uncordon +
  restore Service ports, wait for 13/13 pods Running 1/1 and `/` = 200) -> run script -> wait ~110-120 s
  (decoys: fault, 120 s, harmless change, ~50-60 s) -> customer walk-through via the port-forward
  (/, product page, add-to-cart, /cart, checkout; codes + timings) plus pods/events/logs -> check journalctl for
  suspend since injection (none happened for any fault) -> snapshot -> append ground truth before the next fault.
- `effect` is what was observed, not what was intended. When customers saw nothing, `service: null` and the
  misconfigured service is listed in `also_ok`.

## Redone / deviations
- U05 (decoy) was redone once: on the first attempt my wait loop overshot (observation ~6 min after injection
  instead of ~3 min). No snapshot was taken from that attempt; the cluster was reset and U05 rerun. On the rerun the
  slow walk-through (~70 s, pages took 21 s) put the snapshot ~2.5 min after the decoy change.
- U06 was meant to OOMKill recommendationservice (40Mi limit) but it ran at 32Mi and did not OOM in the window;
  recorded honestly as no_effect (latent).
- U07 (wrong email port) turned out silent: orders succeed, only confirmation emails fail (warning logs). Recorded no_effect.
- U22 (liveness on wrong port): my port-forward walk-through saw only 200s, but the frontend was NotReady ~50% of
  the time and the in-cluster loadgenerator saw ~35% failures; recorded degraded. Snapshot ~3.5 min after injection.
- Ad presence check was fixed after U19 (earlier runs only checked that the ad container div existed); this did not
  change any recorded effect (earlier faults either had full page errors or ads were not involved).
- No reset problems. U11 changed the shippingservice Service port; it was restored with a JSON patch before reset.
