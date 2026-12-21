"""Deterministic screening model for interval-mean weather."""

import numpy as np
import pandas as pd
import pvlib

from .quality import DEFAULT_MODE, HORIZON_DEG, enforce_strict, irradiance_quality


def production(weather: pd.DataFrame, site: dict, system: dict) -> pd.DataFrame:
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
    rated_w = system["capacity_kwp"] * 1000
    dc = pvlib.pvsystem.pvwatts_dc(result.poa_w_m2, cell, rated_w, -0.004)
    result["dc_w"] = dc.clip(lower=0) * (1 - system["loss_fraction"])
    limit = rated_w / system["dc_ac_ratio"] / 0.96
    result["ac_w"] = pvlib.inverter.pvwatts(result.dc_w, limit)
    result["ac_kwh"] = result.ac_w * result.hours / 1000
    if not np.isfinite(result.ac_kwh).all():
        raise ValueError("Non-finite PV output")
    return result
