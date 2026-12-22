"""Offline, stage-by-stage checks. See docs/validation/pv_physics.md."""

from itertools import accumulate
from math import cos, isfinite, radians, sin

import pandas as pd
import pytest

from bdsolar import pv


def close(expected, *, energy=False):
    return pytest.approx(expected, abs=1e-9 if energy else 1e-6, rel=1e-12)


def components(tilt, facing, ghi, dni, dhi, zenith=60, sun=180):
    b, z, delta = map(radians, (tilt, zenith, sun - facing))
    projection = cos(z) * cos(b) + sin(z) * sin(b) * cos(delta)
    sky_view = (1 + cos(b)) / 2
    return max(0, dni * projection), dhi * sky_view, ghi * 0.2 * (1 - sky_view)


def inverter_w(dc, ratio, capacity=1):
    if dc == 0:
        return 0.0
    ceiling = 1000 * capacity / ratio
    x = dc * 0.96 / ceiling
    efficiency = (0.9858 - 0.0162 * x - 0.0059 / x) * 0.96 / 0.9637
    return max(0, min(ceiling, dc * efficiency))


@pytest.fixture
def run(monkeypatch):
    observed = {}

    def observe(module, name):
        original = getattr(module, name)

        def capture(*args, **kwargs):
            result = original(*args, **kwargs)
            observed[name] = (args, kwargs, result)
            return result

        monkeypatch.setattr(module, name, capture)

    observe(pv.pvlib.irradiance, "get_total_irradiance")
    observe(pv.pvlib.temperature, "faiman")
    observe(pv.pvlib.pvsystem, "pvwatts_dc")

    def calculate(*, tilt=0, facing=180, zenith=60, boundaries=None,
                  ghi=500, dni=800, dhi=100, air=25, wind=0, loss=0.1,
                  ratio=1.2, capacity=1, minutes=(30,)):
        edges = pd.Timestamp("2026-03-21 06:00Z") + pd.to_timedelta(
            list(accumulate(minutes, initial=0)), unit="min"
        )
        weather = pd.DataFrame(dict(
            start=edges[:-1], end=edges[1:], hours=[m / 60 for m in minutes],
            ghi=ghi, dni=dni, dhi=dhi, temp_air=air, wind_speed=wind,
        ))
        before = weather.copy(deep=True)
        angles = dict.fromkeys(edges, zenith)
        if boundaries is not None:
            angles.update(zip(edges, boundaries, strict=True))
        angles.update(dict.fromkeys(edges[:-1] + (edges[1:] - edges[:-1]) / 2, zenith))

        def position(times, *args, **kwargs):
            return pd.DataFrame({"apparent_zenith": [angles[t] for t in times],
                                 "azimuth": 180.0}, index=times)

        monkeypatch.setattr(pv.pvlib.solarposition, "get_solarposition", position)
        observed.clear()
        result = pv.production(
            weather, dict(lat=23.8103, lon=90.4125, altitude_m=10),
            dict(capacity_kwp=capacity, tilt_deg=tilt, azimuth_deg=facing,
                 loss_fraction=loss, dc_ac_ratio=ratio),
        )
        pd.testing.assert_frame_equal(weather, before, check_exact=True)
        flow = result[["poa_w_m2", "dc_w", "ac_w", "ac_kwh"]]
        assert flow.map(isfinite).all().all()
        assert (flow >= 0).all().all()
        assert (result.ac_w <= 1000 * capacity / ratio + 1e-6).all()
        poa = observed["get_total_irradiance"][2]
        parts = tuple(float(poa[key][0]) for key in
                      ("poa_direct", "poa_sky_diffuse", "poa_ground_diffuse"))
        inputs, _, gross = observed["pvwatts_dc"]
        temp = observed["faiman"][2]
        pd.testing.assert_series_equal(inputs[1], temp, check_exact=True)
        assert all(isfinite(v) for v in (*parts, *temp, *gross))
        return result, parts, temp, gross

    return calculate


@pytest.mark.parametrize("tilt,facing,expected", [
    (0, 180, (400, 100, 0, 500, 45, 460, 414, 398.26602786276777, 0.19913301393138388)),
    (60, 180, (800, 75, 25, 900, 61, 770.4, 693.36, 666.8506933608761, 0.33342534668043805)),
    (60, 0, (0, 75, 25, 100, 29, 98.4, 88.56, 81.71959244872014, 0.04085979622436007)),
], ids=["horizontal", "normal", "rear"])
def test_benchmark(run, tilt, facing, expected):
    frame, parts, temp, gross = run(tilt=tilt, facing=facing)
    row = frame.iloc[0]
    assert row.irradiance_qc == "PASS"
    actual = (*parts, row.poa_w_m2, temp[0], gross[0], row.dc_w, row.ac_w)
    assert actual == close(expected[:-1])
    assert row.ac_kwh == close(expected[-1], energy=True)


@pytest.mark.parametrize("tilt,facing", [(0, 180), (30, 135), (60, 0), (90, 270)])
@pytest.mark.parametrize("ghi,dni,dhi", [(500, 800, 100), (150, 0, 150), (0, 0, 0)])
def test_transposition(run, tilt, facing, ghi, dni, dhi):
    frame, parts, _, _ = run(tilt=tilt, facing=facing, ghi=ghi, dni=dni, dhi=dhi)
    expected = components(tilt, facing, ghi, dni, dhi)
    assert parts == close(expected)
    assert frame.poa_w_m2[0] == close(sum(expected))
    if ghi == 0:
        assert frame.dc_w[0] == frame.ac_w[0] == frame.ac_kwh[0] == 0


@pytest.mark.parametrize("air,flux", [(25, 0), (15, 500), (25, 500), (35, 500), (25, 800)])
def test_faiman_to_dc(run, air, flux):
    winds = [0, 1, 2, 5, 10]
    _, _, temp, gross = run(air=air, wind=winds, ghi=flux, dhi=flux, dni=0,
                            minutes=(30,) * len(winds))
    expected = [air + flux / (25 + 6.84 * w) for w in winds]
    assert temp.tolist() == close(expected)
    assert gross.tolist() == close([flux * (1 - 0.004 * (t - 25)) for t in expected])
    if flux:
        assert (temp.diff().dropna() < 0).all()


def test_dc_temperature_slope(run):
    # Invert the zero-wind Faiman rise (40 K) to prescribe DC input temperatures.
    target = [0, 15, 25, 35, 45, 55, 65]
    frame, _, temp, gross = run(zenith=0, ghi=1000, dni=900, dhi=100,
                                air=[t - 40 for t in target], loss=0, minutes=(30,) * 7)
    assert temp.tolist() == close(target)
    assert gross.tolist() == close([1100, 1040, 1000, 960, 920, 880, 840])
    assert (gross.diff().dropna() < 0).all()
    assert frame.dc_w.tolist() == close(gross.tolist())


@pytest.mark.parametrize("loss", [0, 0.05, 0.10, 0.14, 0.25, 0.50, 1])
def test_single_loss(run, loss):
    frame, _, _, gross = run(loss=loss)
    assert gross[0] == close(460)
    assert frame.dc_w[0] == close(460 - 460 * loss)
    if loss == 1:
        assert frame.dc_w[0] == frame.ac_w[0] == frame.ac_kwh[0] == 0


@pytest.mark.parametrize("capacity", [0.5, 1, 5])
def test_capacity(run, capacity):
    frame, _, _, gross = run(capacity=capacity)
    assert gross[0] == close(460 * capacity)
    assert frame.dc_w[0] == close(414 * capacity)


@pytest.mark.parametrize("ratio", [0.8, 1, 1.2, 1.5, 2, 4])
def test_inverter(run, ratio):
    # At 25 C, a horizontal 1 kWp array gives one watt per W/m².
    flux = [0, 1, 100, 500, 1000]
    frame, _, _, _ = run(zenith=0, ghi=flux, dni=flux, dhi=0, ratio=ratio,
                          air=[25 - g / 25 for g in flux], loss=0, minutes=(30,) * 5)
    assert frame.dc_w.tolist() == close(flux)
    assert frame.ac_w.tolist() == close([inverter_w(p, ratio) for p in flux])
    if ratio >= 1.2:
        assert frame.ac_w.iloc[-1] == close(1000 / ratio)


def test_inverter_at_rated_input(run):
    rated_ac = 1000 / 1.2
    flux = rated_ac / 0.96
    frame, _, _, _ = run(zenith=0, ghi=flux, dni=flux, dhi=0,
                          air=25 - flux / 25, loss=0)
    assert frame.dc_w[0] == close(flux)
    assert frame.ac_w[0] == close(rated_ac)
    assert frame.ac_w[0] / frame.dc_w[0] == pytest.approx(0.96, abs=1e-12, rel=0)


@pytest.mark.parametrize("z", [0, 30, 60, 75, 89.999, 90, 90.001, 120, 180])
@pytest.mark.parametrize("crossing", [False, True])
def test_horizon(run, z, crossing):
    edges = (89, 90) if crossing else None
    frame, _, _, _ = run(zenith=z, boundaries=edges, ghi=100, dni=0, dhi=100)
    row = frame.iloc[0]
    assert row.solar_horizon_crossing == crossing
    assert row.night_radiation == (z >= 90)
    if crossing or z >= 90:
        assert row.irradiance_qc_reason == ("horizon_crossing" if crossing else "nighttime")
    if z >= 90:
        assert row.poa_w_m2 == row.dc_w == row.ac_w == row.ac_kwh == 0
    else:
        assert row.poa_w_m2 == close(100)
        assert row.ac_kwh > 0


def test_dark_night(run):
    frame, _, _, _ = run(zenith=120, ghi=0, dni=0, dhi=0)
    assert not frame.night_radiation[0]
    assert frame.ac_kwh[0] == 0


def test_clipped_energy(run):
    # Oversize DC to hold the real inverter at its 1 kW AC ceiling.
    frame, _, _, _ = run(capacity=2, ratio=2, tilt=60, minutes=(1, 5, 15, 30, 60))
    expected = [1 / 60, 1 / 12, 0.25, 0.5, 1]
    assert frame.ac_w.tolist() == close([1000] * 5)
    assert frame.ac_kwh.tolist() == close(expected, energy=True)
    assert frame.ac_kwh.sum() == close(111 / 60, energy=True)
