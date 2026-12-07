# Blind fault set, round 2 (R01-R24)

Written by an independent fault-author agent (Claude), 2026-12-07, at the request of the TraceProof team.

Rules followed:
- Did not read the TraceProof backend, bench, docs, fixtures (other than writing fixtures/blind2/), round-1 fault scripts,
  faults.yaml, variants, faults/blind*, README.md, contract.md, or faults/sealed/. Only cluster/online-boutique.yaml,
  faults/reset.sh and live `kubectl` output were used to learn the app.
- Faults were chosen for realism (common Kubernetes production failure patterns), not to be easy or hard for any tool.
- Each fault was injected on the kind cluster from a clean reset, observed (~100 s+), snapshotted with
  `python -m collect.bundle RNN ../fixtures/blind2/RNN.json.gz`, and its ground truth appended to faults/blind2.yaml
  immediately. `effect` records what was actually observed, not what was intended.
- New objects carry the label `traceproof-blind=1`.
- Decoys (R04, R24): a real fault, then ~120 s later an unrelated harmless change in another service.
