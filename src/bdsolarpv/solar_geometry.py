"""Approximate solar geometry in degrees and pvlib SPA calculations."""

import numpy as np
import pvlib


def _day(value):
    n = np.asarray(value, dtype=float)
    if not np.all((1 <= n) & (n <= 366)):
        raise ValueError("Expected day of year from 1 to 366.")
    return n


def solar_declination(day_of_year):
    return 23.45 * np.sin(np.radians(360 * (284 + _day(day_of_year)) / 365))


def equation_of_time(day_of_year):
    """Approximate apparent minus mean solar time in minutes."""
    b = np.radians(360 * (_day(day_of_year) - 81) / 365)
    return 9.87 * np.sin(2 * b) - 7.53 * np.cos(b) - 1.5 * np.sin(b)


def solar_time(clock_hours, longitude, day_of_year, utc_offset=6):
    correction = 4 * (longitude - 15 * utc_offset) + equation_of_time(day_of_year)
    return np.asarray(clock_hours) + correction / 60


def hour_angle(solar_hours):
    return 15 * (np.asarray(solar_hours) - 12)


def noon_elevation(latitude, declination):
    return 90 - np.abs(np.asarray(latitude) - declination)


def daylight_duration(latitude, declination):
    """Geometric daylight in hours for an unobstructed horizon."""
    x = -np.tan(np.radians(latitude)) * np.tan(np.radians(declination))
    return 2 * np.degrees(np.arccos(np.clip(x, -1, 1))) / 15


def calculate_solar_position(latitude, declination, solar_time):
    """Return zenith, elevation and clockwise azimuth from apparent solar hours."""
    p, d, w = map(np.radians, (latitude, declination, hour_angle(solar_time)))
    east = -np.cos(d) * np.sin(w)
    north = np.cos(p) * np.sin(d) - np.sin(p) * np.cos(d) * np.cos(w)
    up = np.sin(p) * np.sin(d) + np.cos(p) * np.cos(d) * np.cos(w)
    elevation = np.degrees(np.arcsin(np.clip(up, -1, 1)))
    azimuth = np.degrees(np.arctan2(east, north)) % 360
    return 90 - elevation, elevation, np.where(np.hypot(east, north) < 1e-12, np.nan, azimuth)


def get_solar_position(times, latitude=23.8103, longitude=90.4125, altitude=10):
    """Use timezone-aware pandas timestamps. Defaults represent Dhaka."""
    if times.tz is None:
        raise ValueError("Supply timezone-aware timestamps.")
    return pvlib.solarposition.get_solarposition(
        times, latitude, longitude, altitude=altitude, method="nrel_numpy"
    )


def angle_of_incidence(surface_tilt, surface_azimuth, solar_zenith, solar_azimuth):
    return pvlib.irradiance.aoi(surface_tilt, surface_azimuth, solar_zenith, solar_azimuth)
