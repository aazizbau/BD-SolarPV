import pytest
from bdsolarpv import solar_physics as p


def test_photon_energy():
    assert p.photon_energy_ev(550) == pytest.approx(2.254, abs=0.001)


def test_cutoff():
    assert p.cutoff_wavelength_nm(1.12) == pytest.approx(1107, abs=1)


def test_solar_constant():
    assert p.extraterrestrial_irradiance(1) == pytest.approx(1361, abs=2)


def test_efficiency():
    assert p.module_efficiency(550, 2.583252) == pytest.approx(0.2129, abs=0.0001)


def test_irradiation():
    profile = [0, 100, 300, 500, 700, 850, 950, 900, 750, 550, 350, 150, 0]
    assert p.daily_irradiation_kwh(range(6, 19), profile) == pytest.approx(6.1)


def test_invalid_samples():
    with pytest.raises(ValueError):
        p.photon_energy_ev([550, 0])
    with pytest.raises(ValueError):
        p.daily_irradiation_kwh([1, 1], [500, 600])
