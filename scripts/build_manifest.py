"""Generate cluster/online-boutique.yaml from the vendored upstream manifest.

Changes made (nothing else):
  - ENABLE_TRACING=1, COLLECTOR_SERVICE_ADDR=jaeger:4317 and OTEL_SERVICE_NAME=<service> on app services, so all start at revision 1
    (a fault injected later is then a clean revision 2).
  - loadgenerator USERS=5 to keep RAM low.
Run with the project venv:  .venv/bin/python scripts/build_manifest.py
"""
import pathlib

import yaml

root = pathlib.Path(__file__).resolve().parent.parent
src = root / "cluster" / "online-boutique.upstream.yaml"
dst = root / "cluster" / "online-boutique.yaml"
SKIP_TRACING = {"redis-cart", "loadgenerator"}

docs = [d for d in yaml.safe_load_all(src.read_text()) if d]
for d in docs:
    if d["kind"] != "Deployment":
        continue
    name = d["metadata"]["name"]
    c = d["spec"]["template"]["spec"]["containers"][0]
    env = c.setdefault("env", [])
    if name not in SKIP_TRACING:
        env += [
            {"name": "ENABLE_TRACING", "value": "1"},
            {"name": "COLLECTOR_SERVICE_ADDR", "value": "jaeger:4317"},
            # Without this, spans show up as "unknown_service" and the service map is useless.
            {"name": "OTEL_SERVICE_NAME", "value": name},
        ]
    if name == "loadgenerator":
        for e in env:
            if e["name"] == "USERS":
                e["value"] = "5"

dst.write_text(yaml.safe_dump_all(docs, sort_keys=False))
print(f"wrote {dst.relative_to(root)} ({len(docs)} objects)")
