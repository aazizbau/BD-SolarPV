"""Independent interval and aggregate kWh checks without a PV model."""

from math import fsum
from random import Random

import pandas as pd
import pytest

from bdsolar.billing import balance


def close(value):
    return pytest.approx(value, rel=1e-12, abs=1e-12)


def check_flows(pv, load, hours):
    frame = pd.DataFrame(dict(ac_kwh=pv, load_kwh=load, hours=hours))
    totals = balance(frame, None)
    assert totals["billing"] == "unavailable"
    expected = []
    for row, g, demand in zip(frame.itertuples(), pv, load, strict=True):
        used, bought, sold = row.self_use_kwh, row.import_kwh, row.export_kwh
        reference = (min(g, demand), max(demand - g, 0), max(g - demand, 0))
        expected.append(reference)
        assert (used, bought, sold) == close(reference)
        assert 0 <= used <= min(g, demand)
        assert bought >= 0 and sold >= 0 and min(bought, sold) == 0
        assert used + sold == close(g)
        assert used + bought == close(demand)
    for key, values in zip(("self_use_kwh", "import_kwh", "export_kwh"),
                           zip(*expected), strict=True):
        assert totals[key] == close(fsum(values))
    assert totals["load_kwh"] == close(fsum(load))
    assert totals["self_use_kwh"] + totals["export_kwh"] == close(fsum(pv))
    assert totals["self_use_kwh"] + totals["import_kwh"] == close(fsum(load))


@pytest.mark.parametrize("pv,load,hours", [
    ([0], [0], [1]), ([0], [4], [0.5]), ([4], [0], [0.25]),
    ([2], [2], [1]), ([1.25], [2.75], [0.5]),
    ([0, 5, 2], [3, 1, 2], [1 / 60, 0.5, 1]),
    ([0.1, 0.625, 0.2], [0.2, 0.25, 0.2], [1, 0.25, 0.5]),
    ([1e307, 0.0], [0.0, 1e307], [1, 1]),
])
def test_interval_kwh(pv, load, hours):
    check_flows(pv, load, hours)


def test_seeded_conservation():
    rng = Random(151)
    for size in (1, 7, 96, 365):
        check_flows([rng.random() * 500 for _ in range(size)],
                    [rng.random() * 500 for _ in range(size)],
                    [rng.choice([1 / 60, 0.25, 1]) for _ in range(size)])


@pytest.mark.parametrize("value", [2**62, 2**63])
def test_integer_load_sum(value):
    data = pd.DataFrame({"ac_kwh": [0.0, 0.0], "load_kwh": [value, value]})
    totals = balance(data, None)
    assert totals["load_kwh"] == totals["import_kwh"] == 2 * value


@pytest.mark.parametrize("column", ["load_kwh", "ac_kwh"])
def test_unrepresentable_total(column):
    data = pd.DataFrame({"ac_kwh": [0.0, 0.0], "load_kwh": [0.0, 0.0]})
    data[column] = [1e308, 1e308]
    with pytest.raises(ValueError, match=column):
        balance(data, None)


@pytest.mark.parametrize("column", ["load_kwh", "ac_kwh"])
@pytest.mark.parametrize("bad", [-1, float("nan"), float("inf"), -float("inf"), True, None, "bad"])
def test_invalid_interval(column, bad):
    data = pd.DataFrame({"ac_kwh": [0.0], "load_kwh": [0.0]})
    data[column] = [bad]
    with pytest.raises(ValueError, match=column):
        balance(data, None)
