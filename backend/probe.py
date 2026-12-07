"""Synthetic probe: load the shop's pages like a customer every few seconds. When they fail twice in a row,
start an investigation by itself, so the incident is caught even if no alert rule fires.
Needs the shop reachable at PROBE_URL (default http://localhost:8080, see scripts/port-forwards.sh)."""
from __future__ import annotations

import os
import threading
import time
import urllib.error
import urllib.request

PROBE_URL = os.environ.get("PROBE_URL", "http://localhost:8080")
PATHS = ("/", "/cart")
INTERVAL_S = 5
FAILS_TO_TRIGGER = 2
COOLDOWN_S = 180


def check_once(base: str = PROBE_URL, timeout: float = 8.0) -> dict:
    """{ok, status, path, ms} for the first failing page, or the last page if all are fine."""
    last = {}
    for p in PATHS:
        t = time.time()
        try:
            with urllib.request.urlopen(base + p, timeout=timeout) as r:
                status = r.status
        except urllib.error.HTTPError as e:
            status = e.code
        except Exception:
            status = 0  # unreachable / timeout
        last = {"ok": 200 <= status < 400, "status": status, "path": p, "ms": int((time.time() - t) * 1000)}
        if not last["ok"]:
            return last
    return last


def journey(base: str = PROBE_URL, timeout: float = 8.0) -> dict:
    """One full customer journey: home, a product page, add to cart, cart, checkout (the demo shop's own test card).
    Returns {ok, status, path, ms, journey: True, steps}; on failure path/status are the first failing step.
    Used once per snapshot/investigation (it places a test order), not in the 5 s loop."""
    import http.cookiejar
    import re
    import urllib.parse
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    steps, pid = [], None

    def go(path, data=None):
        t = time.time()
        body = ""
        try:
            req = urllib.request.Request(base + path, data=urllib.parse.urlencode(data).encode() if data else None)
            with op.open(req, timeout=timeout) as r:
                status, body = r.status, r.read().decode(errors="ignore")
        except urllib.error.HTTPError as e:
            status = e.code
        except Exception:
            status = 0
        st = {"ok": 200 <= status < 400, "status": status, "path": path, "ms": int((time.time() - t) * 1000)}
        steps.append(st)
        return st, body

    st, home = go("/")
    if st["ok"]:
        m = re.search(r'href="/product/([A-Z0-9]+)"', home)
        pid = m.group(1) if m else None
    plan = ([("/product/" + pid, None), ("/cart", {"product_id": pid, "quantity": "1"})] if pid else []) + [("/cart", None), ("/cart/checkout", {
        "email": "someone@example.com", "street_address": "1600 Amphitheatre Parkway", "zip_code": "94043", "city": "Mountain View",
        "state": "CA", "country": "United States", "credit_card_number": "4432801561520454", "credit_card_expiration_month": "1",
        "credit_card_expiration_year": "2030", "credit_card_cvv": "672"})]
    for path, data in plan:
        if not steps[-1]["ok"]:
            break
        go(path, data)
    bad = next((x for x in steps if not x["ok"]), None)
    last = bad or steps[-1]
    return {**last, "ok": bad is None and pid is not None, "journey": True, "steps": steps}


class Probe:
    """Runs in a thread. `on_incident(failures)` is called once per incident (with a cool-down)."""

    def __init__(self, on_incident, check=check_once):
        self.on_incident, self.check = on_incident, check
        self.enabled, self.fails, self.last, self.last_trigger = False, 0, {}, 0.0
        self._t = None

    def tick(self):
        self.last = {**self.check(), "at": time.strftime("%H:%M:%S", time.gmtime())}
        self.fails = 0 if self.last["ok"] else self.fails + 1
        if self.fails >= FAILS_TO_TRIGGER and time.time() - self.last_trigger > COOLDOWN_S:
            self.last_trigger = time.time()
            self.on_incident(self.fails, self.last)

    def _loop(self):
        while self.enabled:
            try:
                self.tick()
            except Exception as ex:  # the probe must never crash the API
                self.last = {"ok": False, "status": -1, "error": str(ex)}
            time.sleep(INTERVAL_S)

    def start(self):
        if not self.enabled:
            self.enabled = True
            self._t = threading.Thread(target=self._loop, daemon=True)
            self._t.start()

    def stop(self):
        self.enabled = False
