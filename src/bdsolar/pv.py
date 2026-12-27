"""Deterministic screening model for interval-mean weather."""

import math

import numpy as np
import pandas as pd
import pvlib

from .quality import DEFAULT_MODE, HORIZON_DEG, enforce_strict, irradiance_quality


def _positive_rating(value, name: str) -> float:
    message = f"{name} must be representable as a finite positive number"
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(message)
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(message) from exc
    if not math.isfinite(number) or number <= 0:
        raise ValueError(message)
    return number


def _power_ratings(system: dict) -> tuple[float, float]:
    """Return array and inverter DC ratings in watts without editing inputs."""
    capacity = _positive_rating(system["capacity_kwp"], "capacity_kwp")
    ratio = _positive_rating(system["dc_ac_ratio"], "dc_ac_ratio")
    rated = _positive_rating(capacity * 1000, "rated DC power (capacity_kwp)")
    ac = _positive_rating(rated / ratio, "AC rating (capacity_kwp / dc_ac_ratio)")
    limit = _positive_rating(ac / 0.96, "inverter DC limit after efficiency adjustment")
    return rated, limit


def production(weather: pd.DataFrame, site: dict, system: dict) -> pd.DataFrame:
    rated_w, limit = _power_ratings(system)
    times = pd.DatetimeIndex(weather.start + (weather.end - weather.start) / 2)
    sun = pvlib.solarposition.get_solarposition(
        times, site["lat"], site["lon"], altitude=site["altitude_m"]
    )
    zenith = sun.apparent_zenith.to_numpy()
    ghi, dni, dhi = (weather[c].to_numpy() for c in ("ghi", "dni", "dhi"))
    # Contiguous intervals share endpoints. Evaluate each boundary once and
    # use the midpoint model's strict daytime threshold (90° is night).
    boundaries = pd.DatetimeIndex(pd.concat([weather.start, weather.end.tail(1)]))
    boundary_sun = pvlib.solarposition.get_solarposition(
        boundaries, site["lat"], site["lon"], altitude=site["altitude_m"]
    )
    daylight = boundary_sun.apparent_zenith.to_numpy() < HORIZON_DEG
    crossing = daylight[:-1] != daylight[1:]
    quality = irradiance_quality(weather, zenith, crossing)
    if weather.attrs.get("irradiance_qc_mode", DEFAULT_MODE) == "strict":
        enforce_strict(weather, quality, zenith)

    poa = pvlib.irradiance.get_total_irradiance(
        system["tilt_deg"], system["azimuth_deg"], zenith, sun.azimuth.to_numpy(),
        dni, ghi, dhi, albedo=0.2, model="isotropic",
    )["poa_global"]
    result = pd.concat([weather, quality], axis=1)
    result["solar_horizon_crossing"] = crossing
    result["night_radiation"] = (zenith >= HORIZON_DEG) & ((ghi + dni + dhi) > 0)
    result["poa_w_m2"] = np.where(zenith < HORIZON_DEG, poa, 0)
    cell = pvlib.temperature.faiman(result.poa_w_m2, weather.temp_air, weather.wind_speed)
    dc = pvlib.pvsystem.pvwatts_dc(result.poa_w_m2, cell, rated_w, -0.004)
    if not np.isfinite(dc).all():
        raise ValueError("Non-finite PV DC power")
    result["dc_w"] = dc.clip(lower=0) * (1 - system["loss_fraction"])
    if not np.isfinite(result.dc_w).all():
        raise ValueError("Non-finite PV DC power after losses")
    # Detect invalid inverter arithmetic before internal clipping can hide it.
    try:
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            result["ac_w"] = pvlib.inverter.pvwatts(result.dc_w.to_numpy(), limit)
    except FloatingPointError as exc:
        raise ValueError("Unsupported numerical range in PV inverter calculation") from exc
    if not np.isfinite(result.ac_w).all() or (result.ac_w < 0).any():
        raise ValueError("Invalid PV AC power")
    result["ac_kwh"] = result.ac_w * result.hours / 1000
    if not np.isfinite(result.ac_kwh).all():
        raise ValueError("Non-finite PV output")
    if ((result.ac_w > 0) & (result.ac_kwh == 0)).any():
        raise ValueError("PV interval energy underflow")
    return result
