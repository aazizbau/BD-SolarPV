"""Single-writer result exports with a completion marker and recoverable replacement."""

import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import tempfile

import pandas as pd

from .quality import quality_counts
from .sources import _csv_lines, _validate_weather_intervals


_PAYLOAD = ("intervals.csv", "summary.json", "provenance.json")
_MARKER = "export-manifest.json"
_FILES = (*_PAYLOAD, _MARKER)


class ExportRecoveryError(OSError):
    """Recovery failed. Preserve the staging directory for manual restoration."""


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _manifest(folder):
    hashes = {name: _digest(folder / name) for name in _PAYLOAD}
    identity = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    return {"version": 1, "export_id": identity, "sha256": hashes}


def _document(value):
    try:
        return json.dumps(value, indent=2, allow_nan=False) + "\n"
    except (TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise ValueError(f"Cannot serialize export JSON: {exc}") from exc


def _read_json(path):
    try:
        obj = json.loads(path.read_text(encoding="utf8"))
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"Invalid export JSON in {path.name}: {exc}") from exc
    if not isinstance(obj, dict):
        raise ValueError(f"Expected an object in {path.name}")
    _document(obj)  # Reject NaN and infinity even when accepted by json.loads.
    return obj


def _validate_payload(folder):
    """Cross-check serialized records, QC counts, UTC bounds and additive totals."""
    summary = _read_json(folder / "summary.json")
    provenance = _read_json(folder / "provenance.json")
    if not {"inputs", "weather_sha256", "bdsolar", "assumptions", "warnings",
            "irradiance_qc", "start_utc", "end_utc"} <= provenance.keys():
        raise ValueError("Incomplete export provenance")
    if not all(isinstance(provenance[k], str) for k in ("start_utc", "end_utc")):
        raise ValueError("Invalid export time bounds")
    if not {"warnings", "yield_kwh_per_kwp", "period_hours", "ac_kwh", "billing"} <= summary.keys():
        raise ValueError("Incomplete export summary")
    try:
        with (folder / "intervals.csv").open(encoding="utf8", newline="") as stream:
            reader = csv.reader(_csv_lines(stream), strict=True)
            header = next(reader, [])
            required = {"start", "end", "hours", "ac_kwh", "ac_w", "dc_w", "poa_w_m2",
                        "irradiance_qc", "irradiance_qc_reason"}
            if not required.issubset(header) or len(set(header)) != len(header):
                raise ValueError("Invalid intervals.csv header")
            rows = []
            for row in reader:
                if len(row) != len(header):
                    raise ValueError("Incomplete intervals.csv record")
                rows.append(row)
    except csv.Error as exc:
        raise ValueError(f"Invalid intervals.csv: {exc}") from exc
    if not rows:
        raise ValueError("Empty intervals.csv")
    frame = pd.DataFrame(rows, columns=header)
    hours = frame.hours
    _validate_weather_intervals(frame)
    if (frame.start.iloc[0] != pd.Timestamp(provenance["start_utc"])
            or frame.end.iloc[-1] != pd.Timestamp(provenance["end_utc"])):
        raise ValueError("Interval bounds disagree with provenance")
    if quality_counts(frame.irradiance_qc) != summary.get("irradiance_qc"):
        raise ValueError("Interval QC counts disagree with summary")
    totals = {"hours": "period_hours", "ac_kwh": "ac_kwh"}
    if "load_kwh" in frame or "load_kwh" in summary:
        totals.update({key: key for key in ("load_kwh", "self_use_kwh", "import_kwh", "export_kwh")})
    try:
        if any(float(v) != duration for v, duration in zip(hours, frame.hours)):
            raise ValueError("Interval durations disagree with timestamps")
        for column in ("ac_w", "dc_w", "poa_w_m2"):
            if not all(math.isfinite(float(v)) for v in frame[column]):
                raise ValueError(f"Nonfinite interval {column}")
        for column, field in totals.items():
            values = [float(v) for v in frame[column]]
            if any(not math.isfinite(v) or v < 0 for v in values) or not math.isclose(
                math.fsum(values), summary[field], rel_tol=1e-12, abs_tol=1e-12
            ):
                raise ValueError(f"Interval {column} disagrees with summary")
    except (KeyError, TypeError, OverflowError) as exc:
        raise ValueError(f"Invalid export totals: {exc}") from exc


def verify_export(directory: str | Path) -> dict:
    """Return a verified completion manifest or raise ValueError or OSError."""
    folder = Path(directory)
    if any(not (folder / name).is_file() or (folder / name).is_symlink() for name in _FILES):
        raise ValueError("Incomplete export: expected three regular files and export-manifest.json")
    marker = _read_json(folder / _MARKER)
    if marker != _manifest(folder):
        raise ValueError("Inconsistent export: completion manifest or file hashes differ")
    _validate_payload(folder)
    return marker


def _existing(folder, sources):
    existing = []
    for name in _FILES:
        target = folder / name
        if target.is_symlink():
            raise ValueError(f"Refusing a symbolic link at export target {name}")
        if target in sources:
            raise ValueError(f"Export target {name} would overwrite a simulation source")
        if target.exists():
            if not target.is_file():
                raise ValueError(f"Export target {name} is not a regular file")
            if any(source.exists() and target.samefile(source) for source in sources):
                raise ValueError(f"Export target {name} aliases a simulation source")
            existing.append(name)
    if _MARKER in existing:
        verify_export(folder)
    elif existing:
        if tuple(existing) != _PAYLOAD:
            raise ValueError("Incomplete existing export: use a separate directory")
        _validate_payload(folder)  # Allow a coherent pre-manifest export.
    return existing


def _stage(stage, intervals, documents):
    try:
        intervals.to_csv(stage / "intervals.csv", index=False)
    except (TypeError, ValueError, OverflowError, csv.Error) as exc:
        raise ValueError(f"Cannot serialize intervals.csv: {exc}") from exc
    for name, text in documents.items():
        path = stage / name
        path.write_text(text, encoding="utf8")
        if path.read_text(encoding="utf8") != text:
            raise ValueError(f"Incomplete staged {name}")
    marker = _manifest(stage)
    (stage / _MARKER).write_text(_document(marker), encoding="utf8")
    if verify_export(stage) != marker:
        raise ValueError("Staged export verification failed")


def _publish(folder, stage, existing):
    backup = stage / "previous"
    backup.mkdir()
    for name in existing:
        shutil.copyfile(folder / name, backup / name)
        if _digest(backup / name) != _digest(folder / name):
            raise OSError(f"Failed to back up {name}")

    attempted = []
    try:
        for name in _FILES:  # Publish the completion marker last.
            attempted.append(name)
            os.replace(stage / name, folder / name)
        verify_export(folder)
    except (OSError, ValueError) as exc:
        failures = []
        for name in reversed(attempted):
            try:
                # A failed rename normally leaves the staged source in place.
                # Also handle a reported error after a completed rename.
                if (stage / name).exists():
                    continue
                if name in existing:
                    # Keep all backup copies available if a later restore fails.
                    shutil.copyfile(backup / name, stage / name)
                    os.replace(stage / name, folder / name)
                    if _digest(folder / name) != _digest(backup / name):
                        raise OSError("Restored file differs from backup")
                else:
                    (folder / name).unlink()
            except OSError as error:
                failures.append(f"{name}: {error}")
        if failures:
            raise ExportRecoveryError(
                f"Export failed ({exc}). Recovery failed for {failures}. "
                f"Do not use the destination. Recovery files retained in {stage}"
            ) from exc
        raise OSError(f"Export replacement failed. Changes rolled back: {exc}") from exc


def export_result(result, directory, sources):
    """Stage and verify a complete result before touching any prior files."""
    documents = {"summary.json": _document(result.summary),
                 "provenance.json": _document(result.provenance)}
    folder = Path(directory).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    existing = _existing(folder, sources)
    stage = Path(tempfile.mkdtemp(dir=folder, prefix=".bdsolar-export-"))
    preserve = False
    try:
        _stage(stage, result.intervals, documents)
        _publish(folder, stage, existing)
    except ExportRecoveryError:
        preserve = True
        raise
    finally:
        if not preserve:
            shutil.rmtree(stage)
