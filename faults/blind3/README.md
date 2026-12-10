# Blind set 3 (T01-T24)

Written, injected, observed and snapshotted by an independent fault author. Ground truth is in
`faults/blind3.yaml`; snapshots are in `fixtures/blind3/TNN.json.gz`.

## Rules followed
- Read only `cluster/online-boutique.yaml`, `faults/reset.sh` and live `kubectl` output. Did not read
  `backend/` source (only ran `python -m collect.bundle`), `bench/`, `docs/`, `web/`, other fixtures,
  `faults/*.yaml` (other than writing `blind3.yaml`), `faults/F*.sh`, `faults/blind/`, `faults/blind2/`,
  `faults/variants*`, README.md, the project brief beyond what was auto-loaded, or `faults/sealed/`
  (never opened). Did not run TraceProof or any scoring.
- Faults chosen for realism (common production Kubernetes failure patterns), not to be easy or hard
  for any tool. Every object created is labelled `traceproof-blind=1`.
- Per fault, strictly in order: clean reset (reset.sh + delete `traceproof-blind=1` objects + uncordon
  node; wait for 13 pods Running 1/1 and `/` = 200) -> run script -> wait ~110-130 s (decoys: fault,
  120 s, harmless change, ~40-60 s more) -> customer check (GET /, product page, POST /cart, GET /cart,
  POST /cart/checkout with a cookie jar; codes and timings) plus pods/events/logs -> bundle snapshot ->
  append truth entry before starting the next fault. No earlier entry was edited.
- `effect` is what was observed, not what was intended. Faults that turned out latent are recorded with
  `service: null`, `effect: no_effect` and the misconfigured service in `also_ok` (T02, T04, T17).

## Redone faults
- T11: the host laptop suspended (systemd "The system will suspend now!" at 16:21:53, resumed ~17:29)
  during the wait after the first injection, so the observation/snapshot window would have spanned an
  hour-long gap. It was reset and re-run from scratch; only the second run was snapshotted and recorded.
- A second suspend (17:47:34-18:45:02) happened after the T15 snapshot (taken 17:47:02) and before T16
  was injected, so no fault was affected. After resume the cluster logged a few transient
  "Unauthorized" controller events (adservice EndpointSlice / ReplicaSet updates); they may appear in
  T11-T19 event history and are not part of any fault.

## Notes
- The kind CNI (kindnetd v20240813) does not enforce NetworkPolicy, so no NetworkPolicy fault was used.
- T08 changes a Service `targetPort` (not `port`); reset.sh's re-apply restores it (verified).
- T16 cordons the node; the clean-reset step uncordons it.
