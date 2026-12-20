import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from bdsolar import cache_scenario, Scenario, assess_site, load_scenario, rank_districts, simulate, sweep
from bdsolar.cli import main
from bdsolar.schemas import migrate_course

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/dhaka.json"


def test_headless():
    subprocess.run([sys.executable, "-c",
                    "import bdsolar, sys; assert 'PySide6' not in sys.modules"], check=True)


def test_regression(tmp_path):
    result = simulate(DEMO)
    s = result.summary
    assert s["period_hours"] == 2
    assert s["ac_kwh"] == pytest.approx(6.349995, abs=0.001)
    assert s["savings_bdt"] == pytest.approx(40.0403, abs=0.01)
    assert s["self_use_kwh"] + s["export_kwh"] == pytest.approx(s["ac_kwh"])
    assert s["self_use_kwh"] + s["import_kwh"] == pytest.approx(3.5)
    result.export(tmp_path)
    assert json.loads((tmp_path / "summary.json").read_text()) == s
    assert len(result.provenance["weather_sha256"]) == 64
    assert pd.read_csv(tmp_path / "intervals.csv").hours.tolist() == [0.5, 0.5, 1]


def test_cli(capsys):
    assert main(["run", str(DEMO)]) == 0
    assert json.loads(capsys.readouterr().out) == simulate(DEMO).summary
    assert main(["run", "missing.json"]) == 2
    response = capsys.readouterr()
    assert not response.out and json.loads(response.err)["error"] == "invalid_input"


def test_migration():
    data = load_scenario(DEMO).inputs
    migrated = migrate_course(ROOT / "configs/simulation.yaml", data["weather"],
                              loss_fraction=0.14, dc_ac_ratio=1.2)
    assert migrated["system"] == data["system"]


def test_selection():
    pytest.importorskip("shapely")
    footprints = DEMO.with_name("roofs.geojson")
    site = assess_site(23.8103, 90.4125, DEMO, footprints=footprints)
    assert site.candidates == ["A", "B"]
    assert site.reference_yield == pytest.approx(simulate(DEMO).summary["yield_kwh_per_kwp"])
    assert assess_site(23.8103, 90.4124, footprints=footprints).candidates == ["A"]
    assert assess_site(23, 90, footprints=footprints).candidates == []
    assert assess_site(23, 90).reference_yield is None


def test_sweep():
    assert sweep(DEMO, [0, 23])[1]["ac_kwh"] == simulate(DEMO).summary["ac_kwh"]
    with pytest.raises(ValueError):
        sweep(DEMO, [91])


def test_checksum():
    project = load_scenario(DEMO)
    project.inputs["weather"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="SHA"):
        simulate(project)


@pytest.mark.parametrize("bad", ["2026-03-21T11:05:00", "2026-03-21T11:35:00+06:00"])
def test_bad_weather(tmp_path, bad):
    project = load_scenario(DEMO)
    df = pd.read_csv(DEMO.with_name("demo.csv"))
    df.loc[1, "start"] = bad
    df.to_csv(tmp_path / "demo.csv", index=False)
    with pytest.raises(ValueError):
        simulate(Scenario(project.inputs, tmp_path))


def test_ranking():
    frame = pd.read_csv(DEMO.with_name("districts.csv"))
    scores = rank_districts(frame).score
    assert list(scores[:2]) == [100, 0]
    assert pd.isna(scores.iloc[2])
    frame.loc[1, "reference_yield"] = 1350
    assert list(rank_districts(frame).score[:2]) == [50, 50]
    assert rank_districts(frame.iloc[:1]).score.isna().all()
    frame.loc[0, "year"] = 2024
    with pytest.raises(ValueError):
        rank_districts(frame)


def test_replay(tmp_path):
    source = tmp_path / "input.csv"
    source.write_bytes(DEMO.with_name("demo.csv").read_bytes())
    project = load_scenario(DEMO)
    project.inputs["weather"]["file"] = str(source)
    cached = cache_scenario(project, tmp_path / "cache")
    assert cached == cache_scenario(project, tmp_path / "cache")
    source.unlink()
    assert simulate(cached).summary == simulate(DEMO).summary
    next(cached.parent.glob("*.csv")).write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="SHA"):
        simulate(cached)


def test_leap_day(tmp_path):
    project = load_scenario(DEMO)
    data = DEMO.with_name("demo.csv").read_text().replace("2026-03-21", "2024-02-29")
    (tmp_path / "demo.csv").write_text(data)
    result = simulate(Scenario(project.inputs, tmp_path))
    assert result.intervals.start.dt.day.tolist() == [29, 29, 29]
    assert result.summary["period_hours"] == 2
