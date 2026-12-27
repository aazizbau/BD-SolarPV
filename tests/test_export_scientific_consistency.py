"""Independent consistency checks for staged and already published results."""

import hashlib
import json
import math
from pathlib import Path

import pytest

from bdsolar import Scenario, load_scenario, simulate
from bdsolar.exports import verify_export


DEMO = Path(__file__).resolve().parents[1] / "examples" / "dhaka.json"
FLOWS = ("load_kwh", "self_use_kwh", "import_kwh", "export_kwh")
POWER = ("ac_w", "dc_w", "poa_w_m2")


def publish_unchecked(folder, result):
    """Write the edited payload and independently rebuild the version 1 marker."""
    result.intervals.to_csv(folder / "intervals.csv", index=False)
    for name, obj in [("summary", result.summary), ("provenance", result.provenance)]:
        (folder / f"{name}.json").write_text(json.dumps(obj), encoding="utf8")
    hashes = {name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
              for name in ("intervals.csv", "summary.json", "provenance.json")}
    identity = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    marker = {"version": 1, "sha256": hashes, "export_id": identity}
    (folder / "export-manifest.json").write_text(json.dumps(marker), encoding="utf8")


def reject(folder, result, action, match=None):
    if action == "verify":
        publish_unchecked(folder, result)
        with pytest.raises(ValueError, match=match):
            verify_export(folder)
    else:
        before = snapshot(folder)
        with pytest.raises(ValueError, match=match):
            result.export(folder)
        assert snapshot(folder) == before


@pytest.mark.parametrize("action", ["export", "verify"])
@pytest.mark.parametrize("edit", [
    *POWER, "positive_ac", "ac_kwh", *FLOWS, "simultaneous", "yield",
])
def test_inconsistent(tmp_path, action, edit):
    result = simulate(DEMO)
    frame = result.intervals
    if edit in POWER:
        frame.loc[0, edit] = -100
    elif edit == "positive_ac":
        frame.loc[0, "ac_w"] += 100
    elif edit == "simultaneous":
        # Both conservation equations still hold, but dispatch is impossible.
        for name, change in [("self_use_kwh", -.25), ("import_kwh", .25), ("export_kwh", .25)]:
            frame.loc[0, name] += change
            result.summary[name] += change
    elif edit == "yield":
        result.summary["yield_kwh_per_kwp"] += 1
    else:
        first, second = frame.loc[0, edit], frame.loc[1, edit]
        assert first != second
        frame.loc[0, edit], frame.loc[1, edit] = second, first
        assert math.fsum(frame[edit]) == result.summary[edit]
    reject(tmp_path, result, action)


@pytest.mark.parametrize("action", ["export", "verify"])
@pytest.mark.parametrize("column", [*POWER, "ac_kwh", *FLOWS, "hours", "temp_air", "ghi"])
@pytest.mark.parametrize("bad", [math.inf, -math.inf, math.nan])
def test_nonfinite(tmp_path, action, column, bad):
    result = simulate(DEMO)
    result.intervals[column] = result.intervals[column].astype(float)
    result.intervals.loc[1, column] = bad
    reject(tmp_path, result, action, rf"Interval 2 .*{column}")


@pytest.mark.parametrize("action", ["export", "verify"])
@pytest.mark.parametrize("column", ["ac_kwh", *FLOWS, "hours"])
def test_negative_quantities(tmp_path, action, column):
    result = simulate(DEMO)
    result.intervals.loc[0, column] = -1
    reject(tmp_path, result, action, rf"Interval 1 .*{column}")


@pytest.mark.parametrize("action", ["export", "verify"])
@pytest.mark.parametrize("column", FLOWS)
@pytest.mark.parametrize("table", ["intervals", "summary"])
def test_incomplete_flows(tmp_path, action, column, table):
    result = simulate(DEMO)
    del getattr(result, table)[column]
    reject(tmp_path, result, action, column)


@pytest.mark.parametrize("action", ["export", "verify"])
@pytest.mark.parametrize("capacity", [0, -1, True, None, 10])
def test_capacity(tmp_path, action, capacity):
    result = simulate(DEMO)
    result.provenance["inputs"]["system"]["capacity_kwp"] = capacity
    reject(tmp_path, result, action, "capacity_kwp")


@pytest.mark.parametrize("action", ["export", "verify"])
@pytest.mark.parametrize("hours", [0, 1, .49999999])
def test_duration(tmp_path, action, hours):
    result = simulate(DEMO)
    result.intervals.loc[0, "hours"] = hours
    reject(tmp_path, result, action, "Interval 1 .*hours")


def test_dhaka_and_warnings(tmp_path):
    result = simulate(DEMO)
    result.summary["warnings"].append("Reviewer note")
    result.provenance["warnings"].clear()
    result.export(tmp_path)
    assert verify_export(tmp_path)["version"] == 1
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert summary == result.summary
    expected = dict(ac_kwh=6.349994912917744, yield_kwh_per_kwp=1.2699989825835487,
                    period_hours=2, load_kwh=3.5, self_use_kwh=2.9986202618821274,
                    import_kwh=.5013797381178728, export_kwh=3.3513746510356164,
                    savings_bdt=40.04032657192812)
    for key, value in expected.items():
        assert summary[key] == pytest.approx(value, rel=1e-12, abs=1e-12)
    assert result.provenance["inputs"]["system"]["capacity_kwp"] == 5


def single(folder, load, flux=500, hour=12):
    data = load_scenario(DEMO).inputs
    data.pop("rates")
    start = f"2026-03-21T{hour:02}:00:00+06:00"
    end = f"2026-03-21T{hour:02}:05:00+06:00"
    header = "start,end,ghi,dni,dhi,temp_air,wind_speed"
    values = f"{start},{end},{flux},0,{flux},25,1"
    if load is not None:
        header += ",load_kwh"
        values += f",{load}"
    (folder / "demo.csv").write_text(f"{header}\n{values}\n")
    return simulate(Scenario(data, folder))


@pytest.mark.parametrize("flux,hour,load", [
    (0, 12, 0), (0, 0, 1), (500, 0, 0), (500, 12, 0), (500, 12, 3),
    (500, 12, .01), (500, 12, None), (500, 12, 1e308), (500, 12, 1e-25),
])
def test_five_minutes(tmp_path, flux, hour, load):
    result = single(tmp_path, load, flux, hour)
    row = result.intervals.iloc[0]
    energy = row.ac_w / 12000
    assert row.ac_kwh == pytest.approx(energy, abs=0, rel=1e-14)
    if not hour or not flux:
        assert row.ac_kwh == 0
    if load is None:
        assert set(FLOWS).isdisjoint(result.intervals)
    else:
        parsed_load = row.load_kwh
        if load == 0:
            assert parsed_load == 0
        else:
            # pandas 2.2 can round the CSV token 1e-25 one binary64 ULP lower.
            assert parsed_load > 0
            assert abs(parsed_load - load) <= math.ulp(float(load))
        assert row.self_use_kwh == min(row.ac_kwh, parsed_load)
        assert row.import_kwh == max(parsed_load - row.ac_kwh, 0)
        assert row.export_kwh == max(row.ac_kwh - parsed_load, 0)
    result.export(tmp_path)
    verify_export(tmp_path)


@pytest.mark.parametrize("direction", [0, -1, 1])
def test_near_equal_generation_and_load(tmp_path, direction):
    energy = single(tmp_path, None).summary["ac_kwh"]
    # Construct exactly equal and adjacent binary64 quantities without
    # depending on the weather parser's decimal conversion.
    result = single(tmp_path, 0)
    load = energy + direction * math.ulp(energy)
    for key, value in zip(FLOWS, [load, min(load, energy), max(0, load-energy), max(0, energy-load)]):
        result.intervals[key] = value
        result.summary[key] = value
    result.export(tmp_path)
    verify_export(tmp_path)
    if direction:
        key = "import_kwh" if direction > 0 else "export_kwh"
        result.intervals[key] = 0.
        result.summary[key] = 0.
        reject(tmp_path, result, "verify", key)


@pytest.mark.parametrize("energy", [1e-25, 1., 1e290])
def test_roundoff_boundary(tmp_path, energy):
    result = single(tmp_path, None)
    result.intervals["ac_w"] = energy * 12000
    expected = result.intervals.ac_w.iloc[0] * (5 / 60) / 1000
    for steps in (8, 9):
        actual = float(expected + steps * math.ulp(expected))
        result.intervals["ac_kwh"] = actual
        result.summary.update(ac_kwh=actual, yield_kwh_per_kwp=actual / 5)
        if steps == 8:
            result.export(tmp_path)
            verify_export(tmp_path)
        else:
            reject(tmp_path, result, "verify", "ac_w")


def snapshot(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir()}


@pytest.mark.parametrize("legacy", [True, False])
def test_preserve_prior_export(tmp_path, legacy):
    result = simulate(DEMO)
    result.export(tmp_path)
    (tmp_path / "notes").write_bytes(b"unrelated")
    if legacy:
        (tmp_path / "export-manifest.json").unlink()
    before = snapshot(tmp_path)
    result.intervals.loc[0, "ac_w"] = -100
    with pytest.raises(ValueError, match=r"Interval 1 .*2026-03-21T05:00:00.*ac_w.*-100.*W"):
        result.export(tmp_path)
    assert snapshot(tmp_path) == before


def test_bad_legacy_trio(tmp_path):
    result = simulate(DEMO)
    result.intervals.loc[2, "ac_w"] += 100
    publish_unchecked(tmp_path, result)
    (tmp_path / "export-manifest.json").unlink()
    before = snapshot(tmp_path)
    with pytest.raises(ValueError, match="Interval 3 .*ac_w"):
        simulate(DEMO).export(tmp_path)
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("action", ["export", "verify"])
def test_zero_total_is_not_rounded_to_positive(tmp_path, action):
    result = single(tmp_path, 0)
    result.summary["import_kwh"] = 1e-25
    reject(tmp_path, result, action, "import_kwh")


@pytest.mark.parametrize("action", ["export", "verify"])
def test_missing_observation(tmp_path, action):
    result = simulate(DEMO)
    result.intervals["load_kwh"] = result.intervals.load_kwh.astype(object)
    result.intervals.loc[2, "load_kwh"] = ""
    reject(tmp_path, result, action, "Interval 3 .*load_kwh")


def test_independent_marker_control(tmp_path):
    publish_unchecked(tmp_path, simulate(DEMO))
    assert verify_export(tmp_path)["version"] == 1
