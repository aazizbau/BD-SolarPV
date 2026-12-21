"""SCI-003 interval validation and midpoint/horizon diagnostics."""

import json
from pathlib import Path
from unittest.mock import Mock

import pandas as pd
import pytest

from bdsolar import Scenario, api, load_scenario, pv
from bdsolar.cli import main
from bdsolar.sources import read_weather

DEMO = Path(__file__).resolve().parents[1] / "examples" / "dhaka.json"
DAY = pd.Timestamp("2026-03-21T00:00:00+06:00")


def weather(tmp_path, edges, *, irradiance=200, load=1):
    """Write diffuse-only synthetic weather with explicit interval boundaries."""
    frame = pd.DataFrame({
        "start": edges[:-1], "end": edges[1:],
        "ghi": irradiance, "dni": 0, "dhi": irradiance,
        "temp_air": 25, "wind_speed": 2, "load_kwh": load,
    })
    frame.to_csv(tmp_path / "demo.csv", index=False)
    return Scenario(load_scenario(DEMO).inputs, tmp_path)


def read(project):
    return read_weather(project.directory, project.inputs["weather"])[0]


@pytest.mark.parametrize("minutes", [1, 5, 10, 15, 30, 45, 60])
def test_supported_duration(tmp_path, minutes):
    project = weather(tmp_path, [DAY, DAY + pd.Timedelta(minutes=minutes)])
    assert read(project).hours.iloc[0] == pytest.approx(minutes / 60)


@pytest.mark.parametrize("start", [
    "2026-03-21T23:45Z", "2026-04-30T23:45+06:00",
    "2026-12-31T23:45+06:00", "2024-02-28T23:45+06:00",
])
def test_calendar_crossings(tmp_path, start):
    edges = pd.date_range(start, periods=3, freq="30min")
    frame = read(weather(tmp_path, edges))
    assert frame.hours.tolist() == [0.5, 0.5]
    assert frame.end.iloc[0] == edges[1].tz_convert("UTC")
    assert str(frame.start.dt.tz) == "UTC"


def test_equivalent_offsets_and_mixed_durations(tmp_path):
    project = weather(tmp_path, [DAY, DAY + pd.Timedelta(hours=1)])
    frame = pd.read_csv(tmp_path / "demo.csv").loc[[0, 0, 0]].copy()
    frame["start"] = ["2026-03-21T00:00:00+06:00", "2026-03-20T18:05:00Z",
                      "2026-03-20T19:50:00+01:00"]
    frame["end"] = ["2026-03-21T00:05:00+06:00", "2026-03-21T00:50:00+06:00",
                    "2026-03-20T19:50:00Z"]
    frame.to_csv(tmp_path / "demo.csv", index=False)
    result = read(project)
    assert result.hours.tolist() == pytest.approx([1 / 12, 0.75, 1])
    assert result.start.iloc[1] == result.end.iloc[0]


@pytest.mark.parametrize("seconds", [3600.000001, 3601, 5400, 10800, 21600, 86400, 31 * 86400])
def test_unsupported_duration(tmp_path, seconds):
    start = pd.Timestamp("2026-01-01T00:00:00Z")
    delta = pd.Timedelta(seconds=seconds)
    project = weather(tmp_path, [start, start + delta])
    with pytest.raises(ValueError) as exc:
        read(project)
    message = str(exc.value)
    assert "data record 1" in message and "unsupported" in message.lower()
    assert start.isoformat() in message and (start + delta).isoformat() in message
    assert str(delta) in message and "60 minutes" in message


@pytest.mark.parametrize("hour", [0, 12])
def test_audit_daily_means(tmp_path, hour):
    start = DAY + pd.Timedelta(hours=hour)
    project = weather(tmp_path, [start, start + pd.Timedelta(days=1)], load=24)
    with pytest.raises(ValueError, match="60 minutes"):
        api.simulate(project)


@pytest.mark.parametrize("record", [1, 2, 3])
def test_unsupported_before_production(tmp_path, monkeypatch, record):
    edges = [DAY]
    for i in range(1, 4):
        edges.append(edges[-1] + pd.Timedelta(minutes=90 if i == record else 30))
    project = weather(tmp_path, edges)
    production = Mock(side_effect=AssertionError("Unsupported interval reached PV"))
    monkeypatch.setattr(api, "production", production)
    with pytest.raises(ValueError, match=rf"data record {record}.*60 minutes"):
        api.simulate(project)
    production.assert_not_called()


@pytest.mark.parametrize("start,end,reason", [
    (30, 30, "zero duration"), (30, 29, "negative duration"),
    (0, 30, "duplicate"), (15, 45, "overlap"), (60, 90, "gap"),
    (-30, 0, "out of order"),
])
def test_interval_errors(tmp_path, start, end, reason):
    project = weather(tmp_path, pd.date_range(DAY, periods=3, freq="30min"))
    frame = pd.read_csv(tmp_path / "demo.csv")
    bounds = [(DAY + pd.Timedelta(minutes=m)).tz_convert("UTC") for m in (start, end)]
    frame.loc[1, ["start", "end"]] = [t.isoformat() for t in bounds]
    frame.to_csv(tmp_path / "demo.csv", index=False)
    with pytest.raises(ValueError) as exc:
        read(project)
    message = str(exc.value)
    assert "data record 2" in message and reason in message.lower()
    assert all(t.isoformat() in message for t in bounds)
    assert str(bounds[1] - bounds[0]) in message and "60 minutes" in message


@pytest.mark.parametrize("column", ["start", "end"])
@pytest.mark.parametrize("value,reason", [
    ("2026-03-21T00:30:00", "UTC offset"), ("2026-02-30T00:30:00Z", "invalid timestamp"),
])
def test_bad_timestamp(tmp_path, column, value, reason):
    project = weather(tmp_path, pd.date_range(DAY, periods=3, freq="30min"))
    frame = pd.read_csv(tmp_path / "demo.csv")
    frame.loc[1, column] = value
    frame.to_csv(tmp_path / "demo.csv", index=False)
    with pytest.raises(ValueError) as exc:
        read(project)
    message = str(exc.value)
    assert "data record 2" in message and column in message
    assert value in message and reason in message


def test_cli_unsupported_interval(tmp_path, capsys):
    weather(tmp_path, [DAY, DAY + pd.Timedelta(hours=3)])
    path = tmp_path / DEMO.name
    path.write_bytes(DEMO.read_bytes())
    assert main(["run", str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    error = json.loads(captured.err)
    assert error["error"] == "invalid_input"
    assert "data record 1" in error["message"] and "60 minutes" in error["message"]


@pytest.mark.parametrize("year,minutes,count,hours", [
    (2025, 60, 8760, 8760), (2024, 60, 8784, 8784),
    (2025, 15, 35040, 8760), (2024, 15, 35136, 8784),
])
def test_annual_ingestion(tmp_path, year, minutes, count, hours):
    edges = pd.date_range(f"{year}-01-01", f"{year + 1}-01-01",
                          freq=f"{minutes}min", tz="Asia/Dhaka")
    frame = read(weather(tmp_path, edges, irradiance=0))
    assert len(frame) == count
    assert frame.hours.sum() == hours


def test_dhaka_horizon_export_and_night_radiation(tmp_path):
    edges = pd.date_range(DAY + pd.Timedelta(minutes=30), periods=24, freq="h")
    result = api.simulate(weather(tmp_path, edges))
    flags = result.intervals.solar_horizon_crossing
    assert flags.dtype == bool
    # Dhaka on March 21: local 05:30–06:30 and 17:30–18:30 straddle the horizon.
    assert flags[flags].index.tolist() == [5, 17]
    assert result.intervals.night_radiation.iloc[0]
    assert not result.intervals.night_radiation.iloc[12]
    assert result.intervals.ac_kwh.iloc[0] == 0
    assert result.intervals.ac_kwh.iloc[12] > 0
    warnings = [w for w in result.summary["warnings"] if "horizon" in w]
    assert len(warnings) == 1 and "2 intervals" in warnings[0]
    result.export(tmp_path)
    assert pd.read_csv(tmp_path / "intervals.csv").solar_horizon_crossing.equals(flags)


@pytest.mark.parametrize("hour,midpoint_night", [(5, True), (17, False)])
def test_dhaka_hourly_vs_five_minutes(tmp_path, hour, midpoint_night):
    start = DAY + pd.Timedelta(hours=hour, minutes=30)
    energies = []
    for count in (1, 12):
        edges = pd.date_range(start, periods=count + 1, freq=f"{60 // count}min")
        result = api.simulate(weather(tmp_path, edges, load=1 / count))
        assert result.intervals.solar_horizon_crossing.sum() == 1
        assert result.summary["period_hours"] == pytest.approx(1)
        energies.append(result.summary["ac_kwh"])
    assert (energies[0] == 0) == midpoint_night
    assert energies[1] > 0
    assert energies[0] != pytest.approx(energies[1])


def test_horizon_equality_and_midpoint_independence(tmp_path, monkeypatch):
    edges = pd.date_range(DAY, periods=5, freq="h")
    project = weather(tmp_path, edges)

    def position(times, *args, **kwargs):
        # Midpoints stay in daylight. Only the endpoint classification changes.
        angles = pd.Series([91, 90, 89, 90, 91], index=edges.tz_convert("UTC"))
        zenith = angles.reindex(times, fill_value=45)
        return pd.DataFrame({"apparent_zenith": zenith, "azimuth": 180}, index=times)

    monkeypatch.setattr(pv.pvlib.solarposition, "get_solarposition", position)
    result = api.simulate(project)
    assert result.intervals.solar_horizon_crossing.tolist() == [False, True, True, False]
    assert result.intervals.ac_w.nunique() == 1
    assert result.intervals.ac_w.iloc[0] > 0


def test_constant_ac_integration(tmp_path, monkeypatch):
    edges = DAY + pd.to_timedelta([0, 5, 20, 50, 110], unit="min")
    project = weather(tmp_path, edges)
    monkeypatch.setattr(pv.pvlib.inverter, "pvwatts", lambda *args: 1000.0)
    result = api.simulate(project)
    assert result.intervals.ac_kwh.tolist() == pytest.approx([1 / 12, 0.25, 0.5, 1.0])


def test_dhaka_billing_and_flags():
    result = api.simulate(DEMO)
    assert not result.intervals.solar_horizon_crossing.any()
    assert not any("horizon" in w for w in result.summary["warnings"])
    assert result.summary["before_bdt"] == pytest.approx(35)
    assert result.summary["after_bdt"] == pytest.approx(-5.040326571928121)
    assert result.summary["savings_bdt"] == pytest.approx(40.04032657192812)
