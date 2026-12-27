"""Versioned input validation and portable result exports."""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml
from jsonschema import Draft202012Validator

from .exports import export_result
from .pv import _power_ratings

SCHEMA = json.loads(Path(__file__).with_name("scenario.schema.json").read_text("utf8"))


@dataclass(frozen=True)
class Scenario:
    inputs: dict
    directory: Path
    # Private origin, deliberately outside dataclass serialization.
    _source = None
    _snapshot_id = None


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
    _sources = ()

    def export(self, directory: str | Path) -> None:
        """Publish the three result files and their completion manifest."""
        export_result(self, directory, self._sources)


def load_scenario(source: str | Path | Scenario) -> Scenario:
    if isinstance(source, Scenario):
        raw, directory = source.inputs, source.directory
    else:
        path = Path(source)
        raw = _decode_project(path, path.read_bytes())
        directory = path.resolve().parent
    if not isinstance(raw, dict):
        raise ValueError("A scenario must be a JSON object")
    system = raw.get("system")
    if isinstance(system, dict) and {"capacity_kwp", "dc_ac_ratio"} <= system.keys():
        _power_ratings(system)
    json.dumps(raw, allow_nan=False)
    error = next(Draft202012Validator(SCHEMA).iter_errors(raw), None)
    if error:
        raise ValueError(f"{error.json_path}: {error.message}")
    if isinstance(source, Scenario):
        return source
    scenario = Scenario(raw, directory)
    object.__setattr__(scenario, "_source", path.resolve())
    return scenario


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate scenario key {key!r}")
        result[key] = value
    return result


def _location(mark):
    return f"line {mark.line + 1}, column {mark.column + 1}"


class _ScenarioLoader(yaml.SafeLoader):
    """Local YAML policy for JSON-shaped inputs. Never flatten merge keys."""

    _tags = {
        "scalar": {"str", "int", "float", "bool", "null"},
        "sequence": {"seq"},
        "mapping": {"map"},
    }

    def compose_node(self, parent, index):
        alias = self.check_event(yaml.events.AliasEvent)
        node = super().compose_node(parent, index)
        if alias and not isinstance(node, yaml.ScalarNode):
            raise ValueError("YAML aliases may reference scalars only")
        return node

    def construct_object(self, node, deep=False):
        prefix = "tag:yaml.org,2002:"
        if not node.tag.startswith(prefix) or node.tag[len(prefix):] not in self._tags[node.id]:
            raise ValueError(f"Unsupported YAML tag at {_location(node.start_mark)}")
        if not isinstance(node, yaml.ScalarNode):
            return super().construct_object(node, deep=deep)
        try:
            return super().construct_object(node, deep=deep)
        except (ValueError, KeyError, OverflowError, IndexError):
            raise ValueError(f"Invalid YAML scalar at {_location(node.start_mark)}") from None

    def construct_mapping(self, node, deep=False):
        result = {}
        for key, value in node.value:
            where = _location(key.start_mark)
            if key.tag == "tag:yaml.org,2002:merge" or key.value == "<<":
                raise ValueError(f"YAML merge keys are unsupported at {where}")
            if not isinstance(key, yaml.ScalarNode) or key.tag != self.DEFAULT_SCALAR_TAG:
                raise ValueError(f"Expected a YAML string key at {where}")
            if key.value in result:
                raise ValueError(f"Duplicate YAML key {key.value!r} at {where}")
            result[key.value] = self.construct_object(value, deep=deep)
        return result


def _decode_yaml(text):
    try:
        return yaml.load(text, Loader=_ScenarioLoader)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f" at {_location(mark)}" if mark else ""
        # PyYAML's default diagnostics can include the entire input line.
        raise ValueError(f"Invalid scenario YAML{where}") from None
    except RecursionError:
        raise ValueError("Scenario YAML nesting too deep") from None


def _decode_project(path, blob):
    text = blob.decode("utf8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        return _decode_yaml(text)
    try:
        return json.loads(text, object_pairs_hook=_unique_pairs)
    except RecursionError as exc:
        raise ValueError("Scenario JSON nesting too deep") from exc


def migrate_course(source: str | Path, weather: dict, *, loss_fraction: float,
                   dc_ac_ratio: float) -> dict:
    """Convert the course YAML using explicit losses instead of its fixed PR."""
    raw = _decode_yaml(Path(source).read_text("utf8"))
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
