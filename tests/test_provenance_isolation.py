"""ARCH-001: completed runs must not alias editable scenario inputs."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest
import yaml

from bdsolar import Scenario, api, assess_site, cache_scenario, load_scenario, simulate, sweep

DEMO = Path(__file__).resolve().parents[1] / "examples" / "dhaka.json"


@pytest.fixture
def project(tmp_path):
    (tmp_path / "demo.csv").write_bytes(DEMO.with_name("demo.csv").read_bytes())
    path = tmp_path / "dhaka.json"
    path.write_bytes(DEMO.read_bytes())
    scenario = load_scenario(path)
    scenario.inputs["weather"]["irradiance_qc_mode"] = "strict"
    return scenario


@pytest.mark.parametrize("section,key,value", [
    ("system", "capacity_kwp", 50),
    ("system", "tilt_deg", 35),
    ("system", "azimuth_deg", 90),
    ("system", "loss_fraction", 0.25),
    ("system", "dc_ac_ratio", 1.5),
    ("site", "lat", 22.0),
    ("site", "lon", 91.0),
    ("site", "altitude_m", 100),
    ("weather", "file", "another.csv"),
    ("weather", "dataset", "revised"),
    ("weather", "kind", "historical"),
    ("weather", "irradiance_qc_mode", "warn"),
    ("rates", "import_bdt_kwh", 12),
    ("rates", "export_bdt_kwh", 4),
])
def test_edit_after_run(project, section, key, value):
    original = deepcopy(project.inputs)
    result = simulate(project)
    project.inputs[section][key] = value
    snapshot = result.provenance["inputs"]
    assert snapshot == original
    assert snapshot is not project.inputs
    assert snapshot[section] is not project.inputs[section]


@pytest.mark.parametrize("action", ["replace", "clear"])
def test_replace_or_clear_inputs(project, action):
    original = deepcopy(project.inputs)
    result = simulate(project)
    if action == "replace":
        project.inputs["system"] = {"capacity_kwp": 50}
    else:
        project.inputs.clear()
    assert result.provenance["inputs"] == original


def test_summary_warnings_are_independent(project):
    result = simulate(project)
    original = list(result.provenance["warnings"])
    assert original
    result.summary["warnings"].clear()
    assert result.provenance["warnings"] == original


def test_provenance_warnings_are_independent(project):
    result = simulate(project)
    original = list(result.summary["warnings"])
    result.provenance["warnings"].append("reviewed")
    assert result.summary["warnings"] == original
    assert result.summary["warnings"] is not result.provenance["warnings"]


def test_independent_metadata_and_results(project):
    first, second = simulate(project), simulate(project)
    expected_inputs = deepcopy(project.inputs)
    expected_summary = deepcopy(first.summary)
    expected_metadata = deepcopy(second.provenance)
    a, b = first.provenance, second.provenance
    assert a["assumptions"] is not b["assumptions"]
    assert a["warnings"] is not b["warnings"]
    assert first.summary["irradiance_qc"] is not second.summary["irradiance_qc"]
    for key in ("below_split_ratio", "at_or_above_split_ratio"):
        bounds = a["irradiance_qc"]["thresholds"][key]
        assert bounds is not b["irradiance_qc"]["thresholds"][key]
        bounds.clear()
    a["assumptions"].clear()
    a["irradiance_qc"]["mode"] = "warn"
    a["inputs"]["rates"]["import_bdt_kwh"] = 0
    assert project.inputs == expected_inputs
    assert second.provenance == expected_metadata
    assert first.summary == second.summary == expected_summary
    assert a["inputs"]["system"] is not b["inputs"]["system"]


def test_three_runs_of_one_scenario(project):
    results = []
    for capacity in (5, 10, 50):
        project.inputs["system"]["capacity_kwp"] = capacity
        result = simulate(project)
        results.append((result, deepcopy(result.summary), list(result.provenance["assumptions"])))
    project.inputs["system"]["capacity_kwp"] = 75
    for capacity, (result, original, assumptions) in zip((5, 10, 50), results):
        assert result.provenance["inputs"]["system"]["capacity_kwp"] == capacity
        assert result.provenance["assumptions"] == assumptions
        assert result.summary == original
        assert result.summary["ac_kwh"] == pytest.approx(6.349994912917744 * capacity / 5)
        assert result.intervals.ac_kwh.sum() == pytest.approx(original["ac_kwh"])


@pytest.mark.parametrize("kind", ["json", "yaml", "programmatic"])
def test_scenario_sources(project, tmp_path, kind):
    original = deepcopy(project.inputs)
    if kind == "programmatic":
        source = Scenario(deepcopy(original), tmp_path)
    else:
        path = tmp_path / f"scenario.{kind}"
        path.write_text(yaml.safe_dump(original) if kind == "yaml" else json.dumps(original))
        source = load_scenario(path)
        assert simulate(path).provenance["inputs"] == original
    other = simulate(project)
    result = simulate(source)
    source.inputs["site"]["lat"] = 0
    assert result.provenance["inputs"] == other.provenance["inputs"] == original
    assert result.provenance["inputs"]["site"] is not other.provenance["inputs"]["site"]


def test_snapshot_precedes_weather_and_calculation(project, monkeypatch):
    expected = simulate(DEMO)
    original = deepcopy(project.inputs)
    read_weather = api.read_weather

    def edit_caller(directory, spec):
        project.inputs["site"]["lat"] = 0
        project.inputs["weather"]["irradiance_qc_mode"] = "warn"
        project.inputs["rates"]["import_bdt_kwh"] = 0
        project.inputs["system"]["capacity_kwp"] = 10
        return read_weather(directory, spec)

    monkeypatch.setattr(api, "read_weather", edit_caller)
    result = simulate(project)
    assert result.summary == expected.summary
    assert result.provenance["inputs"] == original
    assert result.provenance["irradiance_qc"]["mode"] == "strict"


def test_export_after_edits(project, tmp_path):
    original = deepcopy(project.inputs)
    digest = hashlib.sha256((tmp_path / "demo.csv").read_bytes()).hexdigest()
    first = simulate(project)
    warnings = list(first.provenance["warnings"])
    project.inputs["system"]["capacity_kwp"] = 50
    project.inputs["site"]["lon"] = 91
    project.inputs["rates"]["export_bdt_kwh"] = 5
    project.inputs["weather"].update(dataset="changed", irradiance_qc_mode="warn")
    other = simulate(project)
    edited = deepcopy(project.inputs)
    other_metadata = deepcopy(other.provenance)
    other_summary = deepcopy(other.summary)
    first.summary["warnings"].clear()
    dest = tmp_path / "export"
    first.export(dest)
    exported = json.loads((dest / "provenance.json").read_text(encoding="utf8"))
    assert exported["inputs"] == original
    assert exported["warnings"] == warnings
    assert exported["weather_sha256"] == digest
    assert exported["irradiance_qc"]["mode"] == "strict"
    assert exported == first.provenance
    assert json.loads((dest / "summary.json").read_text())["warnings"] == []
    json.dumps([exported, first.summary], allow_nan=False)
    assert project.inputs == edited
    assert other.provenance == other_metadata
    assert other.summary == other_summary


def test_related_workflows_leave_inputs_unchanged(project, tmp_path):
    original = deepcopy(project.inputs)
    assert len(sweep(project, [0, 23])) == 2
    assert project.inputs == original
    site = assess_site(original["site"]["lat"], original["site"]["lon"], data=project)
    assert site.reference_yield is not None
    assert project.inputs == original
    cached = cache_scenario(project, tmp_path / "cache")
    assert simulate(cached).summary == simulate(project).summary
    assert project.inputs == original


def test_revalidate_edits_and_enforce_strict_qc(project, tmp_path):
    project.inputs["system"]["capacity_kwp"] = -1
    with pytest.raises(ValueError, match="capacity_kwp"):
        simulate(project)
    project.inputs["system"]["capacity_kwp"] = 5
    csv = tmp_path / "demo.csv"
    csv.write_bytes(csv.read_bytes().replace(b",740,", b",0,"))
    with pytest.raises(ValueError, match="zero_ghi_with_positive_components"):
        simulate(project)
