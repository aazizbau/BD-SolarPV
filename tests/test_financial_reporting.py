"""Independent currency references and controlled PySAM 8 model checks."""

from copy import deepcopy
from decimal import Decimal
from importlib.util import find_spec
import json
import math

import pytest

from bdsolar import __version__
from bdsolar.finance import cashloan
from bdsolar.financial_reporting import ExchangeRate, financial_report
from test_finance_regression import YEARS, residential


FX = ExchangeRate(120, "2026-01-01", "Illustrative assumption")
RAW = dict(npv=10000, irr=15, payback=6, discounted_payback=8, lcoe_nom=5, lcoe_real=4,
           cf_after_tax_cash_flow=(-10000, 0, 500), cf_energy_value=[0, -20, 100],
           cf_energy_net=[0, 100, 150])


def report(raw=RAW, **kwargs):
    options = dict(native_currency="USD", reporting_currency="BDT",
                   exchange_rate=FX, analysis_period=2)
    return financial_report(raw, **{**options, **kwargs})


def test_units_and_json():
    original = deepcopy(RAW)
    result = report(base_year=2025, price_basis="nominal flows", assumptions=("Synthetic",))
    assert json.loads(json.dumps(result, allow_nan=False)) == result
    assert result["software_version"] == __version__
    assert result["base_year"] == 2025 and result["years"] == [0, 1, 2]
    assert result["exchange_rate"] == dict(direction="BDT per USD", value=120,
                                           effective_date=FX.effective_date, source=FX.source)
    assert result["native_currency"] == "USD" and result["reporting_currency"] == "BDT"
    m = result["metrics"]
    for key, value, unit in [
        ("npv", 1200000, "BDT"), ("irr", 15, "%"), ("payback", 6, "years"),
        ("discounted_payback", 8, "years"), ("lcoe_nom", 6, "BDT/kWh"),
        ("lcoe_real", 4.8, "BDT/kWh"), ("cf_after_tax_cash_flow", [-1200000, 0, 60000], "BDT"),
        ("cf_energy_value", [0, -2400, 12000], "BDT"), ("cf_energy_net", [0, 100, 150], "kWh"),
    ]:
        assert m[key]["status"] == "available"
        assert (m[key]["value"], m[key]["unit"]) == (value, unit)
    m["cf_energy_net"]["value"][1] = 0
    assert RAW == original


def test_usd():
    result = report(reporting_currency="USD", exchange_rate=None)
    assert result["base_year"] is result["price_basis"] is result["exchange_rate"] is None
    m = result["metrics"]
    assert m["npv"]["value"] == 10000
    assert m["lcoe_nom"]["value"] == 0.05
    assert m["lcoe_real"]["value"] == 0.04
    assert m["lcoe_nom"]["unit"] == "USD/kWh"


@pytest.mark.parametrize("amount", [-10000, 0, 123.456789])
@pytest.mark.parametrize("rate", [120, 119.875])
def test_decimal(amount, rate):
    m = report(dict(npv=amount, lcoe_real=amount),
               exchange_rate=ExchangeRate(rate, FX.effective_date, FX.source))["metrics"]
    expected = Decimal(str(amount)) * Decimal(str(rate))
    assert m["npv"]["value"] == pytest.approx(float(expected), rel=1e-14)
    assert m["lcoe_real"]["value"] == pytest.approx(float(expected / 100), rel=1e-14)


@pytest.mark.parametrize("rate", [0, -1, True, math.nan, math.inf, -math.inf])
def test_rate(rate):
    with pytest.raises(ValueError):
        report(exchange_rate=ExchangeRate(rate, FX.effective_date, FX.source))


@pytest.mark.parametrize("options", [
    dict(exchange_rate=None), dict(native_currency="BDT"), dict(reporting_currency="EUR"),
    dict(exchange_rate=ExchangeRate(120, "invalid", "test")),
    dict(exchange_rate=ExchangeRate(120, FX.effective_date, "")),
    dict(reporting_currency="USD"), dict(base_year=True), dict(analysis_period=3),
])
def test_invalid_metadata(options):
    with pytest.raises(ValueError):
        report(**options)


@pytest.mark.parametrize("key", list(RAW))
@pytest.mark.parametrize("bad", [True, math.inf, -math.inf, None])
def test_invalid_output(key, bad):
    with pytest.raises(ValueError, match=key):
        report({key: [0, bad, 1] if key.startswith("cf_") else bad})


@pytest.mark.parametrize("raw", [
    dict(npv=math.nan), dict(lcoe_nom=math.nan), dict(cf_energy_net=[0, math.nan, 1]),
    dict(npv=1e308), dict(cf_after_tax_cash_flow=[-1e308, 0, 1]), dict(lcoe_real=1.7e308),
])
def test_nonfinite_or_overflow(raw):
    with pytest.raises(ValueError):
        report(raw)


def test_missing_and_undefined():
    m = report(dict(irr=math.nan, payback=math.nan, private=math.inf))["metrics"]
    assert "private" not in m
    assert m["npv"]["status"] == "missing" and m["npv"]["value"] is None
    for key in ("irr", "payback"):
        assert m[key]["status"] == "unavailable" and m[key]["value"] is None
        assert m[key]["reason"]
    json.dumps(m, allow_nan=False)


def controlled(scale):
    """Scale only the explicit residential fixture's monetary inputs."""
    benefits = [4000 * scale] * YEARS
    model = residential(benefits)  # Builds both bill vectors from scaled benefits.
    model["FinancialParameters"]["debt_fraction"] = 0
    costs = model["SystemCosts"]
    costs["total_installed_cost"] *= scale
    for key in ("om_capacity", "om_fixed", "om_production"):
        costs[key] = [v * scale for v in costs[key]]
    for row in model["Depreciation"]["depr_basis_mat"]:
        row[1] *= scale
    for group in ("TaxCreditIncentives", "PaymentIncentives"):
        for key, value in model[group].items():
            if key.endswith(("_amount", "_maxvalue")):
                model[group][key] = ([v * scale for v in value] if isinstance(value, list)
                                     else value * scale)
    # All monthly credit/charge matrices and hourly charges are exactly zero.
    for key, rows in model["ChargesByMonth"].items():
        if key.endswith("_ym"):
            assert all(v == 0 for row in rows for v in row)
    for key in ("year1_hourly_dc_with_system", "year1_hourly_ec_with_system"):
        assert model["TimeSeries"][key] == [0]
    return cashloan(model, [1.] * 8760, benefits)


@pytest.mark.skipif(find_spec("PySAM") is None, reason="requires finance extra")
def test_actual_cashloan():
    import PySAM

    values = [100] * YEARS
    original = cashloan(residential(values), [1.] * 8760, values)
    raw = controlled(1)
    scaled = controlled(120)
    for case in (original, raw):
        result = report(case, analysis_period=YEARS, engine_version=PySAM.__version__)
        json.dumps(result, allow_nan=False)
        m = result["metrics"]
        for key in ("irr", "payback", "discounted_payback"):
            if case is original:
                assert math.isnan(case[key])
                assert m[key]["status"] == "unavailable" and m[key]["value"] is None
            else:
                assert math.isfinite(case[key]) and m[key]["value"] == case[key]
                assert scaled[key] == pytest.approx(case[key], rel=1e-10)
        for key in ("npv", "lcoe_nom", "lcoe_real", "cf_energy_value",
                    "cf_after_tax_cash_flow", "cf_energy_net"):
            multiplier = Decimal(1 if key == "cf_energy_net" else 120)
            divisor = 100 if key.startswith("lcoe") else 1
            annual = key.startswith("cf_")
            native = case[key] if annual else [case[key]]
            expected = [Decimal(str(v)) * multiplier for v in native]
            normalized = [float(v / divisor) for v in expected]
            assert m[key]["value"] == pytest.approx(normalized if annual else normalized[0],
                                                    rel=1e-13)
            if case is raw:
                target = [float(v) for v in expected]
                assert scaled[key] == pytest.approx(target if annual else target[0],
                                                    rel=1e-10, abs=1e-8)
