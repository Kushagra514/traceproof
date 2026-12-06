"""Run every check on saved bundles of real faults. No cluster, no Gemini needed."""
import os

import pytest
import yaml

from checks import CHECKS
from collect.bundle import Replay, load
from diagnose import diagnose

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
TRUTH = yaml.safe_load(open(os.path.join(ROOT, "faults", "faults.yaml")))


def bundle(name):
    p = os.path.join(ROOT, "fixtures", f"{name}.json.gz")
    if not os.path.exists(p):
        pytest.skip(f"{p} not captured")
    return Replay(load(p))


def test_healthy_shop_has_no_confirmed_cause():
    d = diagnose(bundle("healthy"))
    assert d["cause"] is None, [r.to_dict() for r in d["confirmed"]]


@pytest.mark.parametrize("fid", [f for f in TRUTH if f != "F12"])
def test_names_the_right_service(fid):
    d = diagnose(bundle(fid))
    assert d["cause"] is not None, "no confirmed cause"
    assert d["cause"].service == TRUTH[fid]["service"]


@pytest.mark.parametrize("fid", [f for f in TRUTH if f != "F12"])
def test_uses_the_expected_check(fid):
    d = diagnose(bundle(fid))
    assert d["cause"] is not None and d["cause"].check == TRUTH[fid]["check"]


def test_every_confirmed_result_has_rerunnable_evidence():
    d = diagnose(bundle("F08"))
    for r in d["confirmed"]:
        assert r.evidence and all(e["cmd"].startswith("kubectl ") and e["excerpt"] for e in r.evidence)


def test_decoy_is_ruled_out_and_real_cause_found():
    b = bundle("F12")
    d = diagnose(b)
    assert d["cause"].service == "cartservice" and d["cause"].check == "env_diff"
    decoy = CHECKS["change_before_errors"](bundle("F12"), "paymentservice", {"first_error": d["narrow"]["first_error"]})
    assert decoy.label == "ruled_out", decoy.summary
