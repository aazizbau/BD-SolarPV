"""Shared application services. No network calls or GUI imports."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import platform

import pandas as pd
import pvlib

from . import __version__
from .billing import _finite, _total, balance
from .geo import _query, candidates
from .pv import production
from .quality import ABSOLUTE_WARNING, DEFAULT_MODE, quality_counts, quality_provenance
from .schemas import Result, Scenario, SiteAssessment, load_scenario
from .sources import read_weather
from .cache import _replay


def simulate(source: str | Path | Scenario, *, offline: bool = True) -> Result:
    if not offline:
        raise ValueError("This preview supports only local weather files")
    # Files already parse into fresh inputs. For editable scenarios, validate
    # and run the same private snapshot that will be recorded in provenance.
    if isinstance(source, Scenario):
        source = deepcopy(source)
    project = load_scenario(source)
    data = project.inputs
    if project._snapshot_id:
        project, weather, digest = _replay(project)
        data = project.inputs
    else:
        weather, digest = read_weather(project.directory, data["weather"])
    mode = data["weather"].get("irradiance_qc_mode", DEFAULT_MODE)
    # Attach the scenario policy to the input frame, separate from measured columns.
    weather.attrs["irradiance_qc_mode"] = mode
    frame = production(weather, data["site"], data["system"])
    energy = _total(frame.ac_kwh, "ac_kwh")
    warnings = ["Canopy and nearby building shading are unknown."]
    if data["weather"]["kind"] == "synthetic":
        warnings.append("Synthetic example. Do not use as measured weather.")
    if frame.night_radiation.any():
        warnings.append("Radiation at night was excluded using interval midpoint.")
    crossings = int(frame.solar_horizon_crossing.sum())
    if crossings:
        unit = "interval" if crossings == 1 else "intervals"
        warnings.append(
            f"Modelled solar horizon crossing in {crossings} {unit}. "
            "Midpoint estimates near sunrise or sunset may be less accurate."
        )
    qc = quality_counts(frame.irradiance_qc)
    if qc["warned"] or qc["failed"]:
        warnings.append(f"Irradiance QC: {qc['warned']} WARN, {qc['failed']} FAIL.")
    if frame.closure_error_w_m2.abs().max() > ABSOLUTE_WARNING:
        warnings.append(f"Irradiance closure error exceeds {ABSOLUTE_WARNING:g} W/m2.")
    summary = {
        "irradiance_qc": qc,
        "ac_kwh": energy,
        "yield_kwh_per_kwp": _finite(energy / data["system"]["capacity_kwp"], "yield_kwh_per_kwp"),
        "period_hours": _total(frame.hours, "period_hours"),
        "warnings": warnings,
        **balance(frame, data.get("rates")),
    }
    provenance = {
        "irradiance_qc": quality_provenance(mode),
        "inputs": data, "weather_sha256": digest, "crs": "EPSG:4326",
        "bdsolar": __version__, "python": platform.python_version(),
        "pvlib": pvlib.__version__, "pandas": pd.__version__,
        "start_utc": frame.start.iloc[0].isoformat(), "end_utc": frame.end.iloc[-1].isoformat(),
        "assumptions": ["Interval midpoint", "Isotropic sky", "Albedo 0.2",
                        "Faiman", "PVWatts gamma -0.004/K", "Inverter efficiency 0.96"],
        "uncertainty": "Uncalibrated screening result",
        "tariff_revision": None, "warnings": warnings.copy(),
    }
    if project._snapshot_id:
        provenance["snapshot_sha256"] = project._snapshot_id
    result = Result(summary, frame, provenance)
    weather_path = (project.directory / data["weather"]["file"]).resolve()
    result._sources = (weather_path,) if project._source is None else (project._source, weather_path)
    return result


def _editable_project(source: str | Path | Scenario) -> Scenario:
    """Validate before deriving a scenario, since replace drops snapshot identity."""
    project = load_scenario(source)
    if project._snapshot_id is not None:
        raise ValueError(
            "Verified snapshots are for replay only. "
            "Use a separate editable project for derived calculations."
        )
    return project


def sweep(source: str | Path | Scenario, tilts: list[float]) -> list[dict]:
    project = _editable_project(source)
    rows = []
    for tilt in tilts:
        system = dict(project.inputs["system"], tilt_deg=tilt)
        result = simulate(replace(project, inputs=dict(project.inputs, system=system)))
        rows.append({"tilt_deg": tilt, **result.summary})
    return rows


def assess_site(lat: float, lon: float, data: str | Path | None = None,
                *, footprints: str | Path | None = None) -> SiteAssessment:
    lat, lon = _query(lat, lon)
    roofs = candidates(lat, lon, footprints) if footprints is not None else []
    warnings = []
    if footprints is None:
        warnings.append("No footprint inventory supplied.")
    elif not roofs:
        warnings.append("No matching footprint. Resource only.")
    elif len(roofs) > 1:
        warnings.append("Multiple footprints match. Select a roof explicitly.")
    if data is None:
        return SiteAssessment(roofs, None, warnings + ["Weather unavailable."])
    project = _editable_project(data)
    site = project.inputs["site"]
    if (lat, lon) != (site["lat"], site["lon"]):
        raise ValueError("Coordinates must match the weather scenario")
    reference = dict(capacity_kwp=1, tilt_deg=23, azimuth_deg=180,
                     loss_fraction=0.14, dc_ac_ratio=1.2)
    inputs = dict(project.inputs, system=reference)
    inputs.pop("rates", None)
    result = simulate(replace(project, inputs=inputs))
    return SiteAssessment(roofs, result.summary["ac_kwh"], warnings + result.summary["warnings"],
                          result.summary["period_hours"])
