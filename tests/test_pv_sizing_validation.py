"""Numerical PV sizing boundaries using the synthetic Dhaka inputs."""

import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
import pytest
import yaml

from bdsolar import cache_scenario, load_scenario, load_snapshot, simulate, sweep
from bdsolar import pv


DEMO = Path(__file__).resolve().parents[1] / "examples" / "dhaka.json"
EXTREMES = [
    pytest.param(10**310, 1.2, "capacity_kwp", id="integer-conversion"),
    pytest.param(1e306, 1.2, "rated DC power", id="watts-overflow"),
    pytest.param(5, 1e-320, "AC rating", id="ac-overflow"),
    pytest.param(5, 2.83e-305, "inverter DC limit", id="efficiency-overflow"),
    pytest.param(1e-310, 1e308, "AC rating", id="ac-underflow"),
]


def project(tmp_path, capacity, ratio, kind):
    scenario = load_scenario(DEMO)
    scenario.inputs["system"].update(capacity_kwp=capacity, dc_ac_ratio=ratio)
    if kind == "memory":
        return scenario
    shutil.copyfile(DEMO.with_name("demo.csv"), tmp_path / "demo.csv")
    path = tmp_path / f"project.{kind}"
    encode = json.dumps if kind == "json" else yaml.safe_dump
    path.write_text(encode(scenario.inputs), encoding="utf8")
    return path


@pytest.mark.parametrize("capacity,ratio,reason", EXTREMES)
@pytest.mark.parametrize("kind", ["json", "yaml", "memory"])
def test_invalid_sizing(tmp_path, capacity, ratio, reason, kind):
    source = project(tmp_path, capacity, ratio, kind)
    with pytest.raises(ValueError, match=reason):
        simulate(source)


@pytest.mark.parametrize("field", ["capacity_kwp", "dc_ac_ratio"])
@pytest.mark.parametrize("value", [0, -1, True, False, "5", None, math.nan, math.inf, -math.inf, 10**310])
def test_invalid_fields(field, value):
    scenario = load_scenario(DEMO)
    scenario.inputs["system"][field] = value
    with pytest.raises(ValueError, match=field):
        simulate(scenario)


@pytest.mark.parametrize("capacity,ratio,reason", EXTREMES)
def test_before_pvlib(monkeypatch, capacity, ratio, reason):
    def unexpected(*args, **kwargs):
        pytest.fail("Unexpected pvlib call")

    monkeypatch.setattr(pv.pvlib.solarposition, "get_solarposition", unexpected)
    with pytest.raises(ValueError, match=reason):
        pv.production(None, {}, {"capacity_kwp": capacity, "dc_ac_ratio": ratio})


@pytest.mark.parametrize("capacity,ratio", [
    (1e-310, 1), (0.001, 0.8), (5, 1.2), (100, 1), (500, 4), (1e300, 1.2),
])
def test_supported(tmp_path, capacity, ratio):
    scenario = project(tmp_path, capacity, ratio, "memory")
    before = json.dumps(scenario.inputs)
    result = simulate(scenario)
    assert json.dumps(result.provenance["inputs"]) == before
    assert json.dumps(scenario.inputs) == before
    for key in ("ac_kwh", "yield_kwh_per_kwp"):
        assert 0 < result.summary[key] < math.inf


def test_dhaka():
    summary = simulate(DEMO).summary
    assert summary["ac_kwh"] == pytest.approx(6.349994912917744, rel=0, abs=1e-12)
    assert summary["yield_kwh_per_kwp"] == pytest.approx(1.2699989825835487, rel=0, abs=1e-12)


def test_snapshot_and_sweep(tmp_path):
    path = cache_scenario(DEMO, tmp_path / "cache")
    scenario = load_snapshot(path)
    scenario.inputs["system"]["dc_ac_ratio"] = 1e-320
    with pytest.raises(ValueError, match="AC rating"):
        simulate(scenario)
    with pytest.raises(ValueError, match="AC rating"):
        sweep(scenario, [20])
    blob = json.dumps(scenario.inputs).encode()
    invalid = path.with_name(hashlib.sha256(blob).hexdigest() + ".json")
    invalid.write_bytes(blob)
    with pytest.raises(ValueError, match="AC rating"):
        load_snapshot(invalid)
    with pytest.raises(ValueError, match="AC rating"):
        cache_scenario(invalid, tmp_path / "other")


@pytest.mark.parametrize("capacity,ratio,reason", EXTREMES)
@pytest.mark.parametrize("command", ["run", "sweep"])
def test_cli(tmp_path, command, capacity, ratio, reason):
    path = project(tmp_path, capacity, ratio, "json")
    out = tmp_path / "export"
    if command == "run" and capacity == 5:
        simulate(DEMO).export(out)

    def files():
        return {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}

    before = files()
    options = ["--offline", "--out", str(out)] if command == "run" else ["--tilts", "20"]
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "bdsolar", command, str(path), *options],
        capture_output=True, text=True,
    )
    assert proc.returncode == 2, proc.stderr
    assert proc.stdout == ""
    assert "Traceback" not in proc.stderr
    error = json.loads(proc.stderr)
    assert error["error"] == "invalid_input"
    assert reason in error["message"]
    assert files() == before


@pytest.mark.parametrize("stage", ["DC", "AC"])
def test_nonfinite_power(monkeypatch, stage):
    module, name = ((pv.pvlib.pvsystem, "pvwatts_dc") if stage == "DC"
                    else (pv.pvlib.inverter, "pvwatts"))
    original = getattr(module, name)

    def corrupt(*args, **kwargs):
        power = original(*args, **kwargs)
        power[0] = -np.inf
        return power

    monkeypatch.setattr(module, name, corrupt)
    with pytest.raises(ValueError, match=stage):
        simulate(DEMO)
