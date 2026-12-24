"""Core ledger checks and installed Cashloan settlement sensitivities."""

from copy import deepcopy
from decimal import Decimal, localcontext
from importlib.util import find_spec
import math

import numpy as np
import pytest

from bdsolar.finance import cashloan, reconcile_annual_benefits
from test_finance_regression import YEARS, residential


@pytest.mark.parametrize("before,after,credit,expected", [
    (120000, 40000, 0, 80000),
    (120000, 40000, 10000, 90000),
    (120000, 30000, 0, 90000),
    (50000, 60000, 0, -10000),
    (0, 0, 0, 0),
    (100, -20, -5, 115),
    (0.3, 0.2, 0.01, 0.11),
])
def test_worked_cases(before, after, credit, expected):
    row, = reconcile_annual_benefits(
        [before], [after], analysis_period=1,
        separate_settlement_credit=[credit], supplied_annual_benefit=[expected],
    )
    assert row.operating_year == 1
    assert row.bill_without_pv == before
    assert row.bill_with_pv == after
    assert row.bill_savings == pytest.approx(before - after)
    assert row.separate_settlement_credit == credit
    assert row.calculated_total_benefit == pytest.approx(expected, abs=1e-12)
    assert row.supplied_annual_benefit == expected
    assert row.reconciliation_difference == pytest.approx(0, abs=1e-12)
    assert row.status == "reconciled"


def test_unexplained_difference():
    with pytest.raises(ValueError, match=r"operating year 1.*100000.*90000.*difference 10000"):
        reconcile_annual_benefits([120000], [40000], analysis_period=1,
                                  separate_settlement_credit=[10000],
                                  supplied_annual_benefit=[100000])


def test_unsupplied_totals_and_independent_arrays():
    before = np.array([100, 200, 300])
    after = np.array([50, 220, 300])
    credits = np.array([0, 10, 20])
    original = [a.copy() for a in (before, after, credits)]
    rows = reconcile_annual_benefits(before, after, analysis_period=3,
                                     separate_settlement_credit=credits)
    assert [r.operating_year for r in rows] == [1, 2, 3]
    assert [r.calculated_total_benefit for r in rows] == [50, -10, 20]
    assert all(r.status == "calculated" and r.supplied_annual_benefit is None
               and r.reconciliation_difference is None for r in rows)
    assert rows == reconcile_annual_benefits(before, after, analysis_period=3,
                                             separate_settlement_credit=credits)
    for current, old in zip((before, after, credits), original, strict=True):
        np.testing.assert_array_equal(current, old)


def test_absolute_tolerance_and_no_cross_year_netting():
    row, = reconcile_annual_benefits([0], [0], analysis_period=1,
                                     supplied_annual_benefit=[1e-7])
    assert row.reconciliation_difference == 1e-7
    with pytest.raises(ValueError, match="operating year 1"):
        reconcile_annual_benefits([0], [0], analysis_period=1,
                                  supplied_annual_benefit=[1.01e-7])
    with pytest.raises(ValueError, match="operating year 2.*difference 1"):
        reconcile_annual_benefits([0, 1e12, 1e12], [0, 0, 0], analysis_period=3,
                                  supplied_annual_benefit=[0, 1e12 + 1, 1e12 - 1])


@pytest.mark.parametrize("years", [0, -1, 101, 1.5, True, None, "1", math.nan, math.inf])
def test_bad_period(years):
    with pytest.raises(ValueError, match="analysis_period"):
        reconcile_annual_benefits([1], [0], analysis_period=years)


@pytest.mark.parametrize("field", ["bill_without_pv", "bill_with_pv",
                                   "separate_settlement_credit", "supplied_annual_benefit"])
@pytest.mark.parametrize("bad", [None, True, np.bool_(False), "1", math.nan, math.inf, -math.inf])
def test_invalid_money(field, bad):
    kwargs = dict(bill_without_pv=[1, 1], bill_with_pv=[0, 0],
                  separate_settlement_credit=[0, 0], supplied_annual_benefit=[1, 1])
    kwargs[field][1] = bad
    with pytest.raises(ValueError, match=field + " operating year 2"):
        reconcile_annual_benefits(**kwargs, analysis_period=2)


@pytest.mark.parametrize("field", ["bill_without_pv", "bill_with_pv",
                                   "separate_settlement_credit", "supplied_annual_benefit"])
@pytest.mark.parametrize("bad", [[], [1, 2], [[1]], 1])
def test_invalid_vectors(field, bad):
    kwargs = dict(bill_without_pv=[1], bill_with_pv=[0])
    kwargs[field] = bad
    with pytest.raises(ValueError, match=field):
        reconcile_annual_benefits(**kwargs, analysis_period=1)


@pytest.mark.parametrize("before,after,credits,expected,error", [
    ([1e308], [-1e308], [0], None, "bill savings"),
    ([1e308], [0], [1e308], None, "calculated benefit"),
    ([1e308], [0], [0], [-1e308], "reconciliation difference"),
    ([1e308, 1e308], [0, 0], [0, 0], None, "aggregate"),
    ([1e308, 0], [0, 0], [0, 1e308], None, "aggregate"),
])
def test_overflow(before, after, credits, expected, error):
    with pytest.raises(ValueError, match=error):
        reconcile_annual_benefits(before, after, analysis_period=len(before),
                                  separate_settlement_credit=credits,
                                  supplied_annual_benefit=expected)


@pytest.mark.parametrize("missing", [
    ("utility_bill_wo_sys",), ("utility_bill_w_sys",),
    ("utility_bill_wo_sys", "utility_bill_w_sys"),
])
def test_missing_bills(missing):
    inputs = residential([0] * YEARS)
    for field in missing:
        del inputs["ChargesByMonth"][field]
    with pytest.raises(ValueError, match="both annual utility bills"):
        cashloan(inputs, [1] * 8760, [0] * YEARS)


@pytest.mark.parametrize("parameters", [None, {}, {"analysis_period": True}])
def test_missing_or_invalid_parameters(parameters):
    inputs = residential([0] * YEARS)
    inputs["FinancialParameters"] = parameters
    with pytest.raises(ValueError, match="analysis_period"):
        cashloan(inputs, [1] * 8760, [0] * YEARS)


@pytest.mark.skipif(find_spec("PySAM") is None, reason="Requires the finance extra")
def test_native_bill_arrays_are_not_mutated():
    inputs = residential([100] * YEARS)
    charges = inputs["ChargesByMonth"]
    for key in ("utility_bill_wo_sys", "utility_bill_w_sys", "true_up_credits_ym"):
        charges[key] = np.array(charges[key], dtype=float)
        charges[key].flags.writeable = False
    original = deepcopy(charges)
    result = cashloan(inputs, [1.0] * 8760, [100] * YEARS)
    assert result["npv"] == pytest.approx(-20210.284381, abs=1e-6, rel=0)
    for key, values in original.items():
        assert type(charges[key]) is type(values)
        np.testing.assert_array_equal(charges[key], values)


@pytest.mark.parametrize("field", ["utility_bill_wo_sys", "utility_bill_w_sys"])
@pytest.mark.parametrize("bad", [[1] + [0] * YEARS, [True] + [0] * YEARS,
                                 [0] * YEARS, [0], [[0] * (YEARS + 1)], None])
def test_native_bill_convention(field, bad):
    inputs = residential([0] * YEARS)
    inputs["ChargesByMonth"][field] = bad
    with pytest.raises(ValueError, match=field):
        cashloan(inputs, [1] * 8760, [0] * YEARS)


@pytest.mark.parametrize("field", ["true_up_credits_ym", "net_billing_credits_ym",
                                   "nm_dollars_applied_ym"])
def test_native_credit_overlap(field):
    inputs = residential([0] * YEARS)
    matrix = [[0] * 12 for _ in range(YEARS + 1)]
    matrix[1][-1] = 100
    inputs["ChargesByMonth"][field] = matrix
    snapshot = deepcopy(inputs)
    with pytest.raises(ValueError, match="duplicate settlement.*" + field):
        cashloan(inputs, [1] * 8760, [100] * YEARS, separate_settlement_credit=[100] * YEARS)
    assert inputs == snapshot


def test_invalid_native_year_zero_and_nonfinite():
    inputs = residential([0] * YEARS)
    matrix = inputs["ChargesByMonth"]["true_up_credits_ym"]
    matrix[0][3] = 1
    with pytest.raises(ValueError, match="year zero"):
        cashloan(inputs, [1] * 8760, [0] * YEARS)
    matrix[0][3] = 0
    matrix[7][2] = math.nan
    with pytest.raises(ValueError, match="year 7, month 3"):
        cashloan(inputs, [1] * 8760, [0] * YEARS)


def test_conflict_before_model_creation(monkeypatch):
    if find_spec("PySAM") is not None:
        import PySAM.Cashloan as model
        monkeypatch.setattr(model, "new", lambda: pytest.fail("model constructed"))
    inputs = residential([80000] * YEARS)
    benefits = [90000] * YEARS
    benefits[6] += 10000
    with pytest.raises(ValueError, match="operating year 7.*difference 10000"):
        cashloan(inputs, [1] * 8760, benefits, separate_settlement_credit=[10000] * YEARS)


@pytest.mark.skipif(find_spec("PySAM") is None, reason="Requires the finance extra")
@pytest.mark.parametrize("schedule,reference", [
    ([100] * YEARS, "977.5018635061669"),
    ([100] + [0] * 24, "91.69264624977077"),
    ([0] * 24 + [100], "11.43833116634128"),
], ids=["annual", "year-1", "year-25"])
def test_settlement_exactly_once(schedule, reference):
    with localcontext() as ctx:
        ctx.prec = 50
        factor = Decimal("1.064") * Decimal("1.025")
        expected = sum(Decimal(v) / factor ** t for t, v in enumerate(schedule, 1))
    assert abs(expected - Decimal(reference)) < Decimal("1e-13")
    inputs = residential([0] * YEARS)
    generation = np.ones(8760)
    credits = np.array(schedule, dtype=float)
    benefits = credits.copy()
    snapshot = deepcopy(inputs)
    baseline = cashloan(deepcopy(inputs), generation, [0] * YEARS)
    for _ in range(2):
        result = cashloan(inputs, generation, benefits, separate_settlement_credit=credits)
        assert result["npv"] - baseline["npv"] == pytest.approx(float(expected), abs=1e-8, rel=1e-12)
        assert tuple(result["cf_energy_value"]) == (0, *schedule)
        assert inputs == snapshot
        np.testing.assert_array_equal(credits, schedule)
        np.testing.assert_array_equal(benefits, schedule)
        np.testing.assert_array_equal(generation, np.ones(8760))
