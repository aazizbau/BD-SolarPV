"""Solar energy calculations in SI units unless indicated."""

import numpy as np
from scipy.constants import c, elementary_charge, h
from scipy.integrate import trapezoid

SI_BANDGAP_EV = 1.12
HC_EV_NM = h * c * 1e9 / elementary_charge
AU_M = 149_597_870_700
SOLAR_LUMINOSITY_W = 3.828e26


def _positive(value):
    x = np.asarray(value, dtype=float)
    if not np.all(np.isfinite(x) & (x > 0)):
        raise ValueError("Expected finite positive values.")
    return x


def photon_energy_ev(wavelength_nm):
    return HC_EV_NM / _positive(wavelength_nm)


def cutoff_wavelength_nm(bandgap_ev=SI_BANDGAP_EV):
    return HC_EV_NM / _positive(bandgap_ev)


def extraterrestrial_irradiance(distance_au=1):
    """Return irradiance in W/m^2 outside the atmosphere."""
    return SOLAR_LUMINOSITY_W / (4 * np.pi * (_positive(distance_au) * AU_M) ** 2)


def module_efficiency(power_w, area_m2, irradiance_w_m2=1000):
    """Return a fraction of incident power."""
    ratio = np.asarray(power_w) / (_positive(area_m2) * _positive(irradiance_w_m2))
    if not np.all((ratio >= 0) & (ratio <= 1)):
        raise ValueError("Output must be between zero and incident power.")
    return ratio


def daily_irradiation_kwh(hours, irradiance_w_m2):
    """Integrate instantaneous samples over elapsed hours into kWh/m^2."""
    t, g = (np.asarray(a, dtype=float) for a in (hours, irradiance_w_m2))
    if t.ndim != 1 or t.size < 2 or t.shape != g.shape:
        raise ValueError("Provide at least two paired samples.")
    if not np.isfinite([t, g]).all() or np.any(np.diff(t) <= 0) or np.any(g < 0):
        raise ValueError("Use increasing finite hours and finite nonnegative irradiance.")
    return trapezoid(g, x=t) / 1000
