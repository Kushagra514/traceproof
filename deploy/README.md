Put Kubernetes manifests for changes here. Every pull request that touches `deploy/**.yaml` is checked by
TraceProof Guard (.github/workflows/guard.yml) against a saved snapshot of the cluster, and fails if a change
would break something (for example an address that points at a service that does not exist).
Try it: copy examples/guard/bad-redis-typo.yaml into deploy/ in a pull request.
