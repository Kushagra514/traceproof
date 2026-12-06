"""B1: one Gemini prompt over the raw logs. No tools, no checks, no evidence rules."""
import json

from google.genai import types

import llm

MAX_PER_SERVICE = 120


def run(src):
    _, dep = (lambda e: (e, json.loads(e.stdout)))(src.run("get", "deploy", "-o", "json"))
    chunks = []
    for d in sorted(i["metadata"]["name"] for i in dep["items"]):
        lg = src.run("logs", f"deploy/{d}", "--since=10m", "--tail=300")
        chunks.append(f"=== {d} ===\n" + "\n".join(lg.stdout.splitlines()[-MAX_PER_SERVICE:]))
    prompt = "A Kubernetes shop (Online Boutique) is failing. Here are the recent logs of every service.\n" \
             "Which single service is the root cause? Reply as JSON {\"ranking\": [up to 3 service names, most likely first], \"reason\": \"...\"}.\n\n" + "\n".join(chunks)
    cfg = types.GenerateContentConfig(response_mime_type="application/json")
    resp, u = llm.generate(prompt, cfg)
    try:
        d = json.loads(resp.text)
        ranking = [str(x) for x in d.get("ranking", [])]
    except Exception:
        ranking = []
    return {"ranking": ranking, "tokens_in": u["in"], "tokens_out": u["out"], "claims": 0}
