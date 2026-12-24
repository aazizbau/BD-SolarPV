"""Independent benefit sensitivities for the PySAM 8 residential audit case."""

from copy import deepcopy
from decimal import Decimal, localcontext
from importlib.util import find_spec
import math

import pytest

from bdsolar.finance import cashloan


YEARS = 25
NOMINAL = (1 + Decimal("0.064")) * (1 + Decimal("0.025")) - 1


def present_value(payments, rate=NOMINAL):
    with localcontext() as ctx:
        ctx.prec = 50
        return sum(Decimal(amount) / (1 + rate) ** year
                   for year, amount in enumerate(payments, 1))


def annuity(payment, years, rate=NOMINAL):
    with localcontext() as ctx:
        ctx.prec = 50
        if not rate:
            return Decimal(payment) * years
        return Decimal(payment) * (1 - (1 + rate) ** -years) / rate


def test_independent_annuity():
    assert NOMINAL == Decimal("0.0906")
    reference = present_value([100] * YEARS)
    assert abs(reference - annuity(100, YEARS)) < Decimal("1e-44")
    assert abs(reference - Decimal("977.5018635061669")) < Decimal("1e-13")
    assert present_value([100] * YEARS, Decimal(0)) == annuity(100, YEARS, Decimal(0)) == 2500


def incentives():
    """Explicit zero amounts, tax flags and caps from PySAM 8.0.0."""
    tax, payments = {}, {}
    for region in ("fed", "sta"):
        tax.update({
            f"itc_{region}_amount": [0], f"itc_{region}_percent": [0],
            f"itc_{region}_percent_maxvalue": [1e38],
            f"ptc_{region}_amount": [0], f"ptc_{region}_term": 0,
            f"ptc_{region}_escal": 0,
        })
        for basis in ("fed", "sta"):
            for kind in ("amount", "percent"):
                tax[f"itc_{region}_{kind}_deprbas_{basis}"] = int(region == "fed")
    for region in ("fed", "sta", "uti", "oth"):
        payments.update({
            f"cbi_{region}_amount": 0, f"cbi_{region}_maxvalue": 1e38,
            f"ibi_{region}_amount": 0, f"ibi_{region}_percent": 0,
            f"ibi_{region}_percent_maxvalue": 1e38,
            f"pbi_{region}_amount": [0], f"pbi_{region}_escal": 0,
            f"pbi_{region}_term": 0,
        })
        for basis in ("fed", "sta"):
            payments[f"pbi_{region}_tax_{basis}"] = 1
            for name in (f"cbi_{region}", f"ibi_{region}_amount", f"ibi_{region}_percent"):
                payments[f"{name}_deprbas_{basis}"] = 0
                payments[f"{name}_tax_{basis}"] = 1
    return tax, payments


def residential(benefits):
    """Build a fresh model dictionary without reading an upstream preset."""
    tax, payments = incentives()
    return {
        "FinancialParameters": {
            "analysis_period": YEARS, "system_capacity": 8, "market": 0,
            "debt_fraction": 100, "loan_rate": 7, "loan_term": 25, "mortgage": 1,
            "inflation_rate": 2.5, "real_discount_rate": 6.4,
            "federal_tax_rate": [15], "state_tax_rate": [7],
            "insurance_rate": 0, "property_tax_rate": 0, "salvage_percentage": 0,
            "prop_tax_assessed_decline": 0, "prop_tax_cost_assessed_percent": 100,
        },
        "SystemCosts": {
            "total_installed_cost": 25281.8, "om_capacity": [30], "om_fixed": [0],
            "om_production": [0], "om_capacity_escal": 0, "om_fixed_escal": 0,
            "om_production_escal": 0,
        },
        "Depreciation": {
            "depr_en_basis_mat": 1,
            "depr_basis_mat": [[1, 25281.8, 100, 0, 0, 7], [2, 0, 0, 0, 0, 7]],
        },
        "TaxCreditIncentives": tax, "PaymentIncentives": payments,
        "ChargesByMonth": {
            "charge_w_sys_dc_tou_ym": [[0]], "charge_w_sys_fixed_ym": [[0]],
            "net_billing_credits_ym": [[0]], "nm_dollars_applied_ym": [[0]],
            "true_up_credits_ym": [[0] * 12 for _ in range(YEARS + 1)],
            "utility_bill_wo_sys": [0] + [max(v, 0) for v in benefits],
            "utility_bill_w_sys": [0] + [max(-v, 0) for v in benefits],
        },
        "TimeSeries": {
            "year1_hourly_dc_with_system": [0], "year1_hourly_e_fromgrid": [0],
            "year1_hourly_ec_with_system": [0],
        },
        "SystemOutput": {"degradation": [0]},
        "Lifetime": {"system_use_lifetime_output": 0},
        "LCOS": {"batt_salvage_percentage": 0},
        "ElectricityRates": {"rate_escalation": [0]},
    }


@pytest.fixture
def case():
    if find_spec("PySAM") is None:
        pytest.skip("Cashloan requires the finance extra")
    benefits = [100] * YEARS
    return residential(benefits), [1.0] * 8760, benefits


def run(benefits):
    return cashloan(residential(benefits), [1.0] * 8760, list(benefits))


@pytest.mark.parametrize("benefits", [
    *[pytest.param([value] * YEARS, id=f"annual-{value}") for value in (0, 50, 100, 200)],
    pytest.param([100] + [0] * 24, id="year-1"),
    pytest.param([0] * 24 + [100], id="year-25"),
    pytest.param(list(range(10, 251, 10)), id="increasing"),
    pytest.param([-10] * YEARS, id="negative"),
])
@pytest.mark.usefixtures("case")
def test_incremental_npv(benefits):
    base = run([0] * YEARS)
    result = run(benefits)
    expected = present_value(benefits)
    assert result["npv"] - base["npv"] == pytest.approx(float(expected), abs=1e-8, rel=1e-12)
    assert tuple(result["cf_energy_value"]) == (0, *benefits)
    changes = [a - b for a, b in zip(result["cf_after_tax_cash_flow"],
                                      base["cf_after_tax_cash_flow"], strict=True)]
    assert changes == pytest.approx([0, *benefits], abs=1e-9, rel=1e-12)


@pytest.mark.parametrize("annual,bill_difference,historical", [
    (0, 100, -21187.786244), (100, 100, -20210.284381),
    (200, 100, -19232.782517), (100, 0, -20210.284381),
])
def test_historical_totals(case, annual, bill_difference, historical):
    # The raw observations remain documented. The adapter now rejects mismatches.
    inputs, generation, _ = case
    inputs["ChargesByMonth"]["utility_bill_wo_sys"] = [0] + [bill_difference] * YEARS
    if annual != bill_difference:
        with pytest.raises(ValueError, match="operating year 1.*difference"):
            cashloan(inputs, generation, [annual] * YEARS)
        inputs["ChargesByMonth"]["utility_bill_wo_sys"] = [0] + [annual] * YEARS
    observed = cashloan(inputs, generation, [annual] * YEARS)
    assert observed["npv"] == pytest.approx(historical, abs=1e-6, rel=0)


def test_reproducibility_and_outputs(case):
    snapshot = deepcopy(case)
    result = cashloan(*case)
    assert case == snapshot
    repeated = cashloan(*deepcopy(snapshot))
    for name in ("npv", "lcoe_nom", "lcoe_real"):
        assert math.isfinite(result[name])
        assert result[name] == repeated[name]
    for name in ("irr", "payback", "discounted_payback"):
        assert math.isnan(result[name])
    for name in ("cf_energy_net", "cf_energy_value", "cf_after_tax_cash_flow"):
        assert len(result[name]) == YEARS + 1
        assert all(map(math.isfinite, result[name]))
        assert result[name] == repeated[name]
    assert tuple(result["cf_energy_net"]) == (0, *([8760] * YEARS))


@pytest.mark.parametrize("length", [8759, 8784])
def test_generation_length(case, length):
    inputs, _, benefits = case
    with pytest.raises(ValueError, match="8760"):
        cashloan(inputs, [1.0] * length, benefits)


@pytest.mark.parametrize("value", [-1, math.nan, math.inf, -math.inf])
def test_invalid_generation(case, value):
    inputs, generation, benefits = case
    generation[4000] = value
    with pytest.raises(ValueError, match="8760"):
        cashloan(inputs, generation, benefits)


def test_generation_shape(case):
    inputs, generation, benefits = case
    with pytest.raises(ValueError, match="8760"):
        cashloan(inputs, [generation], benefits)


@pytest.mark.parametrize("benefits", [
    [100] * 24, [100] * 26, [[100] * 25],
    *[[100] * 24 + [value] for value in (math.nan, math.inf, -math.inf)],
])
def test_invalid_benefits(case, benefits):
    inputs, generation, _ = case
    with pytest.raises(ValueError, match="annual|analysis year"):
        cashloan(inputs, generation, benefits)


def test_lifetime_mode(case):
    inputs, generation, benefits = case
    inputs["Lifetime"]["system_use_lifetime_output"] = 1
    with pytest.raises(ValueError, match="Lifetime"):
        cashloan(inputs, generation, benefits)


@pytest.mark.parametrize("field", ["gen", "annual_energy_value"])
def test_duplicate_fields(case, field):
    inputs, generation, benefits = case
    inputs["SystemOutput"][field] = [0]
    with pytest.raises(ValueError, match="only once"):
        cashloan(inputs, generation, benefits)
