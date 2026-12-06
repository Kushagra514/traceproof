"""Faults written AFTER the checks were frozen (faults/variants.yaml). A miss here is a real finding:
fix a real bug in a check, never tune a check to one answer (rule 8)."""
import os

import pytest
import yaml

from collect.bundle import Replay, load
from diagnose import diagnose

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
V = yaml.safe_load(open(os.path.join(ROOT, "faults", "variants.yaml")))


def cause(vid):
    p = os.path.join(ROOT, "fixtures", f"{vid}.json.gz")
    if not os.path.exists(p):
        pytest.skip("not captured")
    return diagnose(Replay(load(p)))["cause"]


@pytest.mark.parametrize("vid", sorted(V))
def test_unseen_fault_service(vid):
    c = cause(vid)
    if V[vid].get("no_effect"):
        assert c is None, f"nothing is broken, but named {c.service}/{c.check}"
        return
    assert c is not None, "no confirmed cause"
    assert c.service == V[vid]["service"], f"named {c.service}/{c.check}: {c.summary}"


def test_decoy_variant_not_fooled():
    c = cause("V10")
    assert c is not None and c.service != V["V10"]["decoy"]


@pytest.mark.parametrize("vid", sorted(V))
def test_unseen_fault_check(vid):
    c = cause(vid)
    if V[vid].get("no_effect"):
        assert c is None
        return
    assert c is not None and c.check in V[vid]["ok_checks"], f"{c.check if c else None}"
