"""B2: the service with the highest log error rate is the cause (what a simple dashboard rule does)."""
from narrow import narrow


def run(src):
    n = narrow(src)
    rate = {s: (v["errors"] / v["lines"] if v["lines"] else 0) for s, v in n["services"].items()}
    ranked = [s for s, r in sorted(rate.items(), key=lambda kv: -kv[1]) if r > 0]
    return {"ranking": ranked, "tokens_in": 0, "tokens_out": 0, "claims": 0}
