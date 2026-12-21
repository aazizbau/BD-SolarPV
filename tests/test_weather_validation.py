"""SCI-001 regression tests using private copies of the Dhaka fixture."""

import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from bdsolar import api
from bdsolar.sources import read_weather

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def weather_file(tmp_path, value, record=2, column="temp_air"):
    with (EXAMPLES / "demo.csv").open(newline="") as source:
        rows = list(csv.DictReader(source))
    rows[record - 1][column] = value
    path = tmp_path / "demo.csv"
    with path.open("w", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return path


@pytest.mark.parametrize("value", [-90, -20, -5, 0, 20, 29, 45, 60])
def test_valid_temperatures_unchanged(tmp_path, value):
    path = weather_file(tmp_path, value)
    frame, digest = read_weather(tmp_path, {"file": path.name})
    assert frame.temp_air.tolist() == [29, value, 31]
    assert digest == hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("value,reason", [
    (-90.01, "outside"), (60.01, "outside"),
    (-999, "outside"), (-9999, "outside"), (999, "outside"), (9999, "outside"),
    (300, "outside"), ("NaN", "non-finite"), ("inf", "non-finite"),
    ("-inf", "non-finite"), ("", "missing"), ("hot", "non-numeric"),
    (True, "boolean"), (False, "boolean"),
])
def test_invalid_temperature_diagnostic(tmp_path, value, reason):
    path = weather_file(tmp_path, value)
    with pytest.raises(ValueError) as exc:
        read_weather(tmp_path, {"file": path.name})
    message = str(exc.value)
    assert "temp_air at data record 2:" in message
    assert str(value) in message
    assert reason in message.lower()
    assert "degrees Celsius" in message
    assert "-90" in message and "60" in message and "inclusive" in message


@pytest.mark.parametrize("record", [1, 2, 3])
def test_reject_before_production(tmp_path, monkeypatch, record):
    weather_file(tmp_path, -999, record)
    project = tmp_path / "dhaka.json"
    project.write_bytes((EXAMPLES / "dhaka.json").read_bytes())
    production = Mock(side_effect=AssertionError("PV received invalid weather"))
    monkeypatch.setattr(api, "production", production)
    with pytest.raises(ValueError, match=rf"temp_air at data record {record}:.*-999"):
        api.simulate(project)
    production.assert_not_called()


def test_cli_invalid_temperature(tmp_path):
    weather_file(tmp_path, 300, record=3)
    project = tmp_path / "dhaka.json"
    project.write_bytes((EXAMPLES / "dhaka.json").read_bytes())
    result = subprocess.run(
        [sys.executable, "-m", "bdsolar", "run", str(project), "--offline"],
        capture_output=True, text=True,
    )
    assert result.returncode == 2
    assert result.stdout == ""
    error = json.loads(result.stderr)
    assert error["error"] == "invalid_input"
    assert "temp_air at data record 3:" in error["message"]
    assert "300" in error["message"]


def test_checksum_checked_before_validation(tmp_path):
    path = weather_file(tmp_path, -999)
    with pytest.raises(ValueError, match="Weather SHA-256 mismatch"):
        read_weather(tmp_path, {"file": path.name, "sha256": "0" * 64})


@pytest.mark.parametrize("column", ["ghi", "dni", "dhi", "wind_speed", "load_kwh"])
def test_other_fields_still_reject_negative_values(tmp_path, column):
    path = weather_file(tmp_path, -1, column=column)
    with pytest.raises(ValueError, match=f"Invalid or missing {column}"):
        read_weather(tmp_path, {"file": path.name})


def test_dhaka_baseline():
    # Absolute tolerance in kWh or hours allows floating-point roundoff only.
    summary = api.simulate(EXAMPLES / "dhaka.json", offline=True).summary
    expected = {
        "ac_kwh": 6.349994912917744,
        "period_hours": 2.0,
        "load_kwh": 3.5,
        "self_use_kwh": 2.9986202618821274,
        "import_kwh": 0.5013797381178728,
        "export_kwh": 3.3513746510356164,
    }
    for key, value in expected.items():
        assert summary[key] == pytest.approx(value, abs=1e-12, rel=0)
