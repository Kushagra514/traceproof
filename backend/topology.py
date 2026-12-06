"""Service map: fixed call graph of Online Boutique + live state from narrowing."""
EDGES = [("frontend", t) for t in ("adservice", "cartservice", "checkoutservice", "currencyservice", "productcatalogservice", "recommendationservice", "shippingservice")] + \
        [("checkoutservice", t) for t in ("cartservice", "currencyservice", "emailservice", "paymentservice", "productcatalogservice", "shippingservice")] + \
        [("recommendationservice", "productcatalogservice"), ("cartservice", "redis-cart")]
SERVICES = sorted({s for e in EDGES for s in e})


def topology(narrow: dict, cause: str | None = None, ts: str = "") -> dict:
    sv = narrow["services"]
    err = {s: (round(min(1.0, v["errors"] / v["lines"]), 2) if v.get("lines") else 0.0) for s, v in sv.items()}
    nodes = []
    for s in SERVICES:
        state = "ok"
        if s in narrow["scaled_to_zero"]:
            state = "down"
        elif s == cause:
            state = "cause"
        elif err.get(s, 0) > 0.05:
            state = "symptom"
        nodes.append({"id": s, "state": state, "err": err.get(s, 0.0), "ready": "0/0" if state == "down" else "1/1"})
    return {"type": "topology", "ts": ts, "nodes": nodes, "edges": [{"s": a, "t": b, "err": err.get(b, 0.0)} for a, b in EDGES]}
