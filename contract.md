# Event contract (frozen for the hackathon)

The backend streams one JSON object per line (SSE `data:`), and records the same lines to `runs/<id>.jsonl`.
The web app only reads these. A real sample is `fixtures/runs/F08.jsonl`; build the UI against it first.
Changing a field needs both Kushagra and Bharath to agree.

Common: every event has `type` and `ts` (UTC `HH:MM:SS`). Extra unknown fields must be ignored.

| type | purpose | fields |
|---|---|---|
| `meta` | first line of a recording | `run_id`, `fault`, `note` |
| `topology` | the service map | `nodes[{id,state,err,ready,p95_ms?}]`, `edges[{s,t,err,rps?}]` |
| `alert` | what woke us up | `title`, `service`, `err`, `source` |
| `stage` | pipeline progress | `name` (`collect`/`narrow`/`hypothesize`/`check`/`explain`), `text` |
| `change` | something changed in the cluster | `id`, `service`, `what`, `diff{before,after}` or `null` |
| `k8s_event` | a Kubernetes event | `reason`, `object`, `text`, `level` (`Normal`/`Warning`) |
| `hypothesis` | a candidate cause (from Gemini) | `id`, `text`, `rank`, `service`, `check` |
| `check_result` | outcome of a check (from code, never Gemini) | `hypothesis`, `label`, `evidence[{id,cmd,excerpt,highlight}]` |
| `verdict` | final answer | `cause` (hypothesis id), `summary`, `claims[{text,evidence[ids]}]` |
| `fix_proposed` | dry-run fix waiting for a human | `id`, `title`, `cmd`, `dry_run`, `diff` |
| `fix_decision` | the human's answer | `id`, `decision` (`approved`/`rejected`), `by` |
| `proof_of_fix` | after Approve: did the errors stop? | `proven` (bool), `service`, `text` |
| `reveal` | judge mode: what was secretly injected | `fault`, `expected`, `named`, `match` |
| `grouping` | many signals, one cause | `signals`, `services`, `cause`, `symptom_services`, `unrelated_services`, `items[{service,kind,text,role}]` |
| `marks` | incident clock | `changed_at`, `first_error` (ISO UTC), `service` |
| `usage` | Gemini cost so far | `calls`, `tokens_in`, `tokens_out` |

Values:
- `label`: `confirmed` | `ruled_out` | `inconclusive` | `not_checked`
- node `state`: `ok` | `symptom` | `cause` | `down`
- `err` is a fraction 0..1.

Rules the UI can rely on:
1. Every `claims[].evidence` id exists in an earlier `check_result.evidence`.
2. Every evidence item has a `cmd` that can be re-run read-only (show it with a copy button).
3. `highlight` is a substring of `excerpt`; mark it in the UI.
4. `fix_proposed` always comes with a dry-run result; nothing changes until `fix_decision` is `approved`.
5. Numbers in `usage` come from real Gemini `usage_metadata`; the benchmark screen reads `bench/results/*.json` only.

## Extra endpoints
- `POST /guard {"command": "kubectl ...", "mode": "live"|"fixture"}` -> `{verdict: allow|warn|block, summary, reasons, evidence[]}`. Read-only; judges a change before it is applied.
- `POST /inject/random` (DEMO_MODE=1): injects a random fault and tells nobody; a `reveal` event follows the next live verdict.
- `POST /verify {"cmd","excerpt","highlight"}` -> re-runs one evidence command (read-only) and returns `status`: `still_true` | `not_found` | `blocked` | `not_runnable` | `error`.
- `POST /probe {"on": bool}`, `GET /auto/stream`: the synthetic shop probe; the stream sends `{type:"probe",...}` every 2 s and `{type:"auto_run", run_id}` when the probe starts an investigation by itself (start the API with `AUTO_PROBE=1` to have it on from the start).
- `POST /guard` also accepts a YAML manifest in `command` (anything starting with `apiVersion`, `kind:`, `---` or `#`).
- `GET /changes/stream`: live change watcher (read-only, every ~3 s). Each message is a `change` with `kind`, `diff`, `risk` (`danger`|`warning`|`ok`, from Guard), `guard` (why) and `evidence`. Set `CHANGE_WATCH=0` to switch it off.
- `GET /topology/stream`: the live service map every ~5 s, shown whenever no investigation is open.
