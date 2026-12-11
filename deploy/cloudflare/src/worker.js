// TraceProof static demo: stands in for backend/app.py, serving investigations recorded by export_demo.py.
// Every event was produced by the real investigator on a saved cluster snapshot; nothing is generated here.
// Not available without a cluster: the live source, fault injection, the probe, live topology, /verify.

const enc = new TextEncoder();
const json = (body, status = 200, headers = {}) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", ...headers } });
const STATIC_NOTE = "Static demo: this needs the live Kubernetes cluster, which is not part of the hosted demo.";

async function asset(env, req, path) {
  const r = await env.ASSETS.fetch(new URL(path, req.url));
  return r.ok ? r.json() : null;
}

function sse(gen, retryMs) {
  const { readable, writable } = new TransformStream();
  const w = writable.getWriter();
  (async () => {
    try {
      if (retryMs) await w.write(enc.encode(`retry: ${retryMs}\n\n`));
      for await (const chunk of gen()) await w.write(enc.encode(chunk));
    } catch (e) { /* client went away */ }
    try { await w.close(); } catch (e) {}
  })();
  return new Response(readable, { headers: { "content-type": "text/event-stream", "cache-control": "no-cache" } });
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const cookie = (req, name) => {
  const m = (req.headers.get("cookie") || "").match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return m ? decodeURIComponent(m[1]) : null;
};
const runKey = (id) => id.split("~")[0];
const now = () => new Date().toISOString().slice(11, 19);

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const p = url.pathname;

    if (p === "/fixtures") return json((await asset(env, req, "/demo/index.json")).fixtures);

    if (p === "/investigate" && req.method === "POST") {
      const b = await req.json().catch(() => ({}));
      const index = await asset(env, req, "/demo/index.json");
      let key, note = null;
      if (b.mode === "replay") key = "replay-F08";
      else if (b.mode === "fixture" && index.fixtures.includes(b.name)) {
        key = `fixture-${b.name}-${b.ai ? "ai" : "rules"}`;
        if (!index.runs[key]) {
          key = `fixture-${b.name}-rules`;
          note = "No recorded AI run for this fault (the Gemini free-tier quota ran out while recording); showing the code-only investigation. AI recordings: F01, F03, F05.";
        }
      } else key = "live";
      const id = `${key}~${crypto.randomUUID().slice(0, 6)}${note ? "~n" : ""}`;
      return json({ id });
    }

    let m = p.match(/^\/stream\/([^/]+)$/);
    if (m) {
      const id = decodeURIComponent(m[1]);
      const key = runKey(id);
      if (key === "live") {
        return sse(async function* () {
          yield `data: ${JSON.stringify({ type: "stage", ts: now(), name: "error", text: STATIC_NOTE + " Pick 'Recording' or 'Saved fault'." })}\n\n`;
          yield "event: end\ndata: {}\n\n";
        });
      }
      const run = await asset(env, req, `/demo/runs/${key}.json`);
      if (!run) return json({ detail: "no such run" }, 404);
      const decision = cookie(req, `tp_${id.replace(/[^A-Za-z0-9]/g, "")}`);
      const events = [...run.events];
      if (id.endsWith("~n")) events.unshift({ type: "stage", ts: events[0]?.ts || now(), name: "note",
        text: "No recorded AI run for this fault (Gemini free-tier quota ran out while recording); showing the code-only investigation." });
      if (decision) events.push({ type: "fix_decision", ts: events[events.length - 1].ts, id: "f1", decision, by: "human", output: "fixture mode: nothing executed" });
      return sse(async function* () {
        for (const e of events) {
          yield `data: ${JSON.stringify(e)}\n\n`;
          if (!decision) await sleep(450);
        }
        yield "event: end\ndata: {}\n\n";
      });
    }

    m = p.match(/^\/approve\/([^/]+)$/);
    if (m && req.method === "POST") {
      const id = decodeURIComponent(m[1]);
      const b = await req.json().catch(() => ({}));
      const index = await asset(env, req, "/demo/index.json");
      if (!index.runs[runKey(id)]?.has_fix || b.fix !== "f1") return json({ detail: "no such proposal" }, 404);
      if (!["approved", "rejected"].includes(b.decision)) return json({ detail: "bad decision" }, 400);
      return json({ executed: false, output: "fixture mode: nothing executed" }, 200, {
        "set-cookie": `tp_${id.replace(/[^A-Za-z0-9]/g, "")}=${b.decision}; Path=/; Max-Age=3600; SameSite=Lax; Secure`,
      });
    }

    m = p.match(/^\/postmortem\/([^/]+)$/);
    if (m) {
      const id = decodeURIComponent(m[1]);
      const run = await asset(env, req, `/demo/runs/${runKey(id)}.json`);
      if (!run) return json({ detail: "no such run" }, 404);
      const d = cookie(req, `tp_${id.replace(/[^A-Za-z0-9]/g, "")}`);
      return json({ markdown: run.postmortem[d] || run.postmortem.none });
    }

    if (p === "/bench/latest") return json(await asset(env, req, "/demo/bench.json"));

    if (p === "/guard" && req.method === "POST") {
      const b = await req.json().catch(() => ({}));
      const g = await asset(env, req, "/demo/guard.json");
      const r = g[(b.command || "").trim()] || g[b.command || ""];
      return r ? json(r) : json({ detail: "Static demo: Guard verdicts are precomputed for the example changes only. Pick one of the examples." }, 400);
    }

    if (p === "/verify" && req.method === "POST") return json({ status: "unavailable", text: STATIC_NOTE });
    if (p === "/probe" && req.method === "POST") return json({ enabled: false });
    if (p === "/runs") return json([]);
    if (p === "/faults") return json({ pool: 0, named: [] });
    if (p.startsWith("/inject") || p === "/reset") return json({ detail: STATIC_NOTE }, 403);

    // Held open like the real server's streams (a closed stream reads as "API offline" in the UI).
    if (p === "/auto/stream")
      return sse(async function* () {
        for (;;) {
          yield `data: ${JSON.stringify({ type: "probe", enabled: false, url: "", fails: 0 })}\n\n`;
          await sleep(25000);
        }
      }, 60000);
    if (p === "/topology/stream" || p === "/changes/stream")
      return sse(async function* () {
        for (;;) { yield ": static demo, no live cluster\n\n"; await sleep(25000); }
      }, 60000);

    return env.ASSETS.fetch(req);
  },
};
