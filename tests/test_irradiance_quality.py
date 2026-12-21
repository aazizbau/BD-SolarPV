"""Independent closure examples and SCI-004 application regressions."""

import json
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from bdsolar import cache_scenario, load_scenario, pv, simulate
from bdsolar.cli import main

DEMO = Path(__file__).resolve().parents[1] / "examples" / "dhaka.json"


def scenario(folder, mode=None, **columns):
    data = json.loads(DEMO.read_text())
    if mode is not None:
        data["weather"]["irradiance_qc_mode"] = mode
    frame = pd.read_csv(DEMO.with_name("demo.csv"))
    for key, values in columns.items():
        frame[key] = values
    frame.to_csv(folder / "demo.csv", index=False)
    path = folder / "project.json"
    path.write_text(json.dumps(data))
    return path


def check(ghi, dni, dhi, zenith, crossing=False):
    from bdsolar.quality import irradiance_quality

    weather = pd.DataFrame({"ghi": [ghi], "dni": [dni], "dhi": [dhi]})
    with np.errstate(divide="raise", invalid="raise", over="raise"):
        result = irradiance_quality(weather, np.array([zenith]), np.array([crossing]))
    assert not np.isinf(result.select_dtypes("number").to_numpy()).any()
    return result.iloc[0]


@pytest.mark.parametrize("ghi,dni,dhi,z,total,error,ratio", [
    (600, 500, 100, 0, 600, 0, 1),
    (490, 800, 100, 60, 500, -10, 0.98),
    (510, 800, 100, 60, 500, 10, 1.02),
    (100, 0, 100, 30, 100, 0, 1),
])
def test_signed_closure(ghi, dni, dhi, z, total, error, ratio):
    row = check(ghi, dni, dhi, z)
    assert row.component_sum_w_m2 == pytest.approx(total)
    assert row.closure_error_w_m2 == pytest.approx(error)
    assert row.closure_ratio == pytest.approx(ratio)
    assert (row.irradiance_qc, row.irradiance_qc_reason) == ("PASS", "consistent")


@pytest.mark.parametrize("zenith,expected", [
    (0, "WARN"), (30, "WARN"), (60, "WARN"), (74.999, "WARN"),
    (75, "PASS"), (75.001, "PASS"), (89, "PASS"), (89.999, "PASS"),
    (90, "NOT_EVALUATED"), (91, "NOT_EVALUATED"),
])
def test_zenith_bands(zenith, expected):
    row = check(110, 0, 100, zenith)
    assert row.irradiance_qc == expected
    if zenith >= 90:
        assert row.irradiance_qc_reason == "nighttime"


@pytest.mark.parametrize("zenith,boundary,direction", [
    (60, 0.92, -1), (60, 1.08, 1), (75, 0.85, -1), (75, 1.15, 1),
])
@pytest.mark.parametrize("step,expected", [(-1, "PASS"), (0, "PASS"), (1, "WARN")])
def test_ratio_limits(zenith, boundary, direction, step, expected):
    # At 60 degrees the projected 800 W/m² beam contributes 400 W/m².
    dni, dhi = (800, 100) if zenith == 60 else (0, 500)
    row = check(500 * (boundary + step * direction * 1e-8), dni, dhi, zenith)
    assert row.irradiance_qc == expected
    assert row.irradiance_qc_reason == (
        "consistent" if expected == "PASS" else "ratio_outside_tolerance"
    )


@pytest.mark.parametrize("total", [0, 1, 49.99, 50, 50.01, 100, 500, 1000])
def test_minimum_component_sum(total):
    row = check(total, 0, total, 30)
    if total <= 50:
        assert (row.irradiance_qc, row.irradiance_qc_reason) == ("NOT_EVALUATED", "low_irradiance")
    else:
        assert row.irradiance_qc == "PASS"
    if total == 0:
        assert pd.isna(row.closure_ratio)


def test_projected_50_is_excluded():
    assert check(50, 100, 0, 60).irradiance_qc == "NOT_EVALUATED"


@pytest.mark.parametrize("ghi,dni,dhi,reason", [
    (0, 0, 1, "zero_ghi_with_positive_components"),
    (0, 1, 0, "zero_ghi_with_positive_components"),
    (0, 700, 120, "zero_ghi_with_positive_components"),
    (50.01, 0, 0, "positive_ghi_without_components"),
])
def test_contradictions_override_low_signal(ghi, dni, dhi, reason):
    row = check(ghi, dni, dhi, 60)
    assert (row.irradiance_qc, row.irradiance_qc_reason) == ("FAIL", reason)
    if not dni and not dhi:
        assert pd.isna(row.closure_ratio)
    else:
        assert row.closure_ratio == 0


def test_50_ghi_without_components():
    row = check(50, 0, 0, 60)
    assert row.irradiance_qc == "NOT_EVALUATED"
    assert pd.isna(row.closure_ratio)


@pytest.mark.parametrize("zenith,crossing,reason", [
    (91, False, "nighttime"), (89, True, "horizon_crossing"), (91, True, "horizon_crossing"),
])
def test_exclusions_override_contradiction(zenith, crossing, reason):
    row = check(0, 700, 120, zenith, crossing)
    assert (row.irradiance_qc, row.irradiance_qc_reason) == ("NOT_EVALUATED", reason)


def test_audit_warn_mode(tmp_path):
    path = scenario(tmp_path, ghi=[0, 810, 820])
    result = simulate(path)
    first = result.intervals.iloc[0]
    assert (first.ghi, first.dni, first.dhi) == (0, 700, 120)
    assert first.ac_kwh == pytest.approx(1.488696, abs=1e-6)
    assert first.irradiance_qc == "FAIL"
    assert first.irradiance_qc_reason == "zero_ghi_with_positive_components"
    assert result.summary["irradiance_qc"]["failed"] == 1
    assert result.provenance["irradiance_qc"]["mode"] == "warn"
    assert result.summary["warnings"].count("Irradiance closure error exceeds 100 W/m2.") == 1


@pytest.mark.parametrize("ghi,record,status,reason", [
    ([0, 810, 820], 1, "FAIL", "zero_ghi_with_positive_components"),
    ([740, 900, 820], 2, "WARN", "ratio_outside_tolerance"),
])
def test_strict_before_poa(tmp_path, monkeypatch, ghi, record, status, reason):
    path = scenario(tmp_path, "strict", ghi=ghi)
    poa = Mock(side_effect=AssertionError("Invalid irradiance reached POA"))
    monkeypatch.setattr(pv.pvlib.irradiance, "get_total_irradiance", poa)
    with pytest.raises(ValueError) as exc:
        simulate(path)
    message = str(exc.value)
    for token in [f"record {record}", status, reason, "GHI", "DNI", "DHI", "start=", "end=",
                  "0.92", "1.08", "50 W/m"]:
        assert token in message
    poa.assert_not_called()


@pytest.mark.parametrize("mode", [None, "warn", "strict"])
def test_dhaka_modes(tmp_path, mode):
    result = simulate(scenario(tmp_path, mode))
    assert result.intervals.irradiance_qc.tolist() == ["PASS"] * 3
    assert result.summary["irradiance_qc"] == dict(
        total=3, passed=3, warned=0, failed=0, not_evaluated=0, evaluated_fraction=1.0
    )
    meta = result.provenance["irradiance_qc"]
    assert meta["mode"] == (mode or "warn")
    assert "BSRN" in meta["reference"]
    assert meta["thresholds"] and meta["method"] and meta["limitations"]
    assert "midpoint" in meta["geometry"]
    for key, expected in dict(
        ac_kwh=6.349994912917744, period_hours=2, load_kwh=3.5,
        self_use_kwh=2.9986202618821274, import_kwh=0.5013797381178728,
        export_kwh=3.3513746510356164, savings_bdt=40.04032657192812,
    ).items():
        assert result.summary[key] == pytest.approx(expected, abs=1e-12, rel=0)


def test_mixed_counts_csv_json_and_cli(tmp_path, capsys):
    path = scenario(tmp_path, "warn", ghi=[0, 120, 0], dni=0, dhi=[120, 100, 0])
    result = simulate(path)
    qc = result.summary["irradiance_qc"]
    assert qc == dict(total=3, passed=0, warned=1, failed=1, not_evaluated=1, evaluated_fraction=2/3)
    assert sum(qc[k] for k in ("passed", "warned", "failed", "not_evaluated")) == qc["total"]
    assert any("WARN" in w and "FAIL" in w for w in result.summary["warnings"])
    json.dumps(result.summary, allow_nan=False)
    json.dumps(result.provenance, allow_nan=False)
    out = tmp_path / "out"
    assert main(["run", str(path), "--out", str(out)]) == 0
    assert json.loads(capsys.readouterr().out) == result.summary
    assert json.loads((out / "summary.json").read_text()) == result.summary
    frame = pd.read_csv(out / "intervals.csv")
    assert frame.irradiance_qc.tolist() == ["FAIL", "WARN", "NOT_EVALUATED"]
    assert frame.irradiance_qc_reason.tolist() == result.intervals.irradiance_qc_reason.tolist()
    assert frame.component_sum_w_m2.tolist() == [120, 100, 0]
    assert pd.isna(frame.closure_ratio.iloc[2])
    assert frame.closure_error_w_m2.tolist() == [-120, 20, 0]


@pytest.mark.parametrize("ghi", [0, 100])
def test_strict_exclusions_dhaka(tmp_path, ghi):
    edges = pd.date_range("2026-03-21 00:30", periods=24, freq="h", tz="Asia/Dhaka")
    path = scenario(tmp_path, "strict")
    pd.DataFrame(dict(start=edges[:-1], end=edges[1:], ghi=ghi, dni=0, dhi=ghi,
                      temp_air=25, wind_speed=2, load_kwh=1)).to_csv(tmp_path / "demo.csv", index=False)
    result = simulate(path)
    frame = result.intervals
    assert frame.irradiance_qc_reason.iloc[0] == "nighttime"
    assert bool(frame.night_radiation.iloc[0]) == (ghi > 0)
    for i in (5, 17):
        assert frame.solar_horizon_crossing.iloc[i]
        assert frame.irradiance_qc_reason.iloc[i] == "horizon_crossing"
        assert frame.irradiance_qc.iloc[i] == "NOT_EVALUATED"
    if ghi == 0:
        assert result.summary["irradiance_qc"]["evaluated_fraction"] == 0


def test_invalid_mode(tmp_path):
    with pytest.raises(ValueError, match="irradiance_qc_mode"):
        load_scenario(scenario(tmp_path, "ignore"))


def test_strict_cli_cache_no_partial_exports(tmp_path, capsys):
    path = scenario(tmp_path, "strict", ghi=[0, 810, 820])
    cached = cache_scenario(path, tmp_path / "cache")
    assert load_scenario(cached).inputs["weather"]["irradiance_qc_mode"] == "strict"
    out = tmp_path / "out"
    assert main(["run", str(cached), "--out", str(out)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    error = json.loads(captured.err)
    assert error["error"] == "invalid_input"
    assert "zero_ghi_with_positive_components" in error["message"]
    assert not out.exists()


def test_absolute_warning_independent_of_ratio(tmp_path):
    result = simulate(scenario(tmp_path, ghi=[200, 100, 100], dni=0, dhi=100))
    assert result.summary["irradiance_qc"]["warned"] == 1
    assert not any("exceeds 100" in w for w in result.summary["warnings"])
