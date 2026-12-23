"""Versioned input validation and portable result exports."""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml
from jsonschema import Draft202012Validator

SCHEMA = json.loads(Path(__file__).with_name("scenario.schema.json").read_text("utf8"))


@dataclass(frozen=True)
class Scenario:
    inputs: dict
    directory: Path


@dataclass(frozen=True)
class SiteAssessment:
    candidates: list[str]
    reference_yield: float | None
    warnings: list[str]
    period_hours: float | None = None


@dataclass
class Result:
    summary: dict
    intervals: pd.DataFrame
    provenance: dict

    def export(self, directory: str | Path) -> None:
        # Validate both JSON documents before touching any existing export.
        documents = {
            name: json.dumps(value, indent=2, allow_nan=False) + "\n"
            for name, value in (("summary", self.summary), ("provenance", self.provenance))
        }
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        self.intervals.to_csv(path / "intervals.csv", index=False)
        for name, text in documents.items():
            (path / f"{name}.json").write_text(text, encoding="utf8")


def load_scenario(source: str | Path | Scenario) -> Scenario:
    if isinstance(source, Scenario):
        raw, directory = source.inputs, source.directory
    else:
        path = Path(source)
        text = path.read_text("utf8")
        raw = yaml.safe_load(text) if path.suffix in {".yaml", ".yml"} else json.loads(text)
        directory = path.resolve().parent
    if not isinstance(raw, dict):
        raise ValueError("A scenario must be a JSON object")
    json.dumps(raw, allow_nan=False)
    error = next(Draft202012Validator(SCHEMA).iter_errors(raw), None)
    if error:
        raise ValueError(f"{error.json_path}: {error.message}")
    return Scenario(raw, directory)


def migrate_course(source: str | Path, weather: dict, *, loss_fraction: float,
                   dc_ac_ratio: float) -> dict:
    """Convert the course YAML using explicit losses instead of its fixed PR."""
    raw = yaml.safe_load(Path(source).read_text("utf8"))
    site, array = raw["site"], raw["array"]
    if site["tz"] != "Asia/Dhaka":
        raise ValueError("Expected the Bangladesh course configuration")
    system = {k: array[k] for k in ("capacity_kwp", "tilt_deg", "azimuth_deg")}
    data = {
        "schema_version": 1,
        "site": {"lat": site["latitude"], "lon": site["longitude"],
                 "altitude_m": site["altitude"]},
        "system": dict(system, loss_fraction=loss_fraction, dc_ac_ratio=dc_ac_ratio),
        "weather": weather,
    }
    return load_scenario(Scenario(data, Path.cwd())).inputs
