import numpy as np
import pandas as pd
import pytest
from bdsolarpv import solar_geometry as g


@pytest.mark.parametrize("day,expected", [(172, 23.45), (355, -23.45)])
def test_declination(day, expected):
    assert g.solar_declination(day) == pytest.approx(expected, abs=0.05)


def test_hour_angle():
    assert list(g.hour_angle([9, 12])) == [-45, 0]


def test_dhaka_winter():
    assert g.noon_elevation(23.8103, -23.44) == pytest.approx(42.75, abs=0.01)


def test_zenith():
    assert np.isnan(g.calculate_solar_position(0, 0, 12)[2])


def test_equinox():
    assert g.daylight_duration(24, 0) == pytest.approx(12)


def test_timezone_required():
    with pytest.raises(ValueError):
        g.get_solar_position(pd.DatetimeIndex(["2026-06-21"]))


def test_spa():
    times = pd.DatetimeIndex(["2026-12-21 12:00"], tz="Asia/Dhaka")
    position = g.get_solar_position(times)
    assert position.index.equals(times)
    assert position.elevation.iloc[0] == pytest.approx(42.75, abs=0.2)


def test_incidence():
    assert g.angle_of_incidence(23, 180, 45, 180) == pytest.approx(22)
