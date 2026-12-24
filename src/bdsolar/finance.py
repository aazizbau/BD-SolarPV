"""Optional low-level PySAM bridge. Callers supply a complete Cashloan model."""

from dataclasses import dataclass
from decimal import Decimal
import math
from numbers import Real

import numpy as np


# Absolute allowance for floating-point arithmetic in one common monetary unit.
RECONCILIATION_TOLERANCE = 1e-7


@dataclass(frozen=True)
class AnnualReconciliation:
    operating_year: int
    bill_without_pv: float
    bill_with_pv: float
    bill_savings: float
    separate_settlement_credit: float
    calculated_total_benefit: float
    supplied_annual_benefit: float | None
    reconciliation_difference: float | None
    status: str


def _number(value, label):
    message = f"{label} must be a finite number"
    if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
        raise ValueError(message)
    try:
        number = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError(message) from exc
    if not math.isfinite(number):
        raise ValueError(message)
    return number


def _period(value):
    years = _number(value, "analysis_period")
    if not years.is_integer() or value != int(years) or not 1 <= years <= 100:
        raise ValueError("analysis_period must be an integer from 1 to 100 years")
    return int(years)


def _annual(values, years, name, *, year_zero=False):
    size = years + int(year_zero)
    array = np.asarray(values, dtype=object)
    if array.shape != (size,):
        raise ValueError(f"{name} requires a one-dimensional array of length {size}")
    if year_zero:
        if _number(array[0], f"{name} year zero") != 0:
            raise ValueError(f"{name} year zero must be zero")
        array = array[1:]
    return [_number(x, f"{name} operating year {i}") for i, x in enumerate(array, 1)]


def reconcile_annual_benefits(bill_without_pv, bill_with_pv, *, analysis_period,
                              separate_settlement_credit=None, supplied_annual_benefit=None):
    """Return one record per operating year, excluding year zero.

    All amounts share one monetary unit. Positive bills are costs. A signed
    settlement must be excluded from both bills. Supplied totals include it.
    Omit the settlement vector only when there is no separate settlement.
    """
    years = _period(analysis_period)
    before = _annual(bill_without_pv, years, "bill_without_pv")
    after = _annual(bill_with_pv, years, "bill_with_pv")
    credits = ([0.0] * years if separate_settlement_credit is None else
               _annual(separate_settlement_credit, years, "separate_settlement_credit"))
    supplied = ([None] * years if supplied_annual_benefit is None else
                _annual(supplied_annual_benefit, years, "supplied_annual_benefit"))
    ledger = []
    for year, (a, b, credit, total) in enumerate(zip(before, after, credits, supplied), 1):
        label = f"operating year {year}"
        savings = _number(a - b, f"{label} bill savings")
        calculated = _number(savings + credit, f"{label} calculated benefit")
        difference = None
        if total is not None:
            difference = _number(total - calculated, f"{label} reconciliation difference")
            if abs(difference) > RECONCILIATION_TOLERANCE:
                raise ValueError(f"Benefit mismatch in {label}: supplied {total}, "
                                 f"calculated {calculated}, difference {difference}")
        ledger.append(AnnualReconciliation(
            year, a, b, savings, credit, calculated, total, difference,
            "calculated" if total is None else "reconciled",
        ))
    for name, amounts in (("bill_without_pv", before), ("bill_with_pv", after),
                          ("settlement", credits), ("supplied benefit", supplied),
                          ("bill savings", [r.bill_savings for r in ledger]),
                          ("total benefit", [r.calculated_total_benefit for r in ledger])):
        if amounts[0] is not None:
            try:
                math.fsum(amounts)
            except OverflowError as exc:
                raise ValueError(f"{name} aggregate exceeds finite range") from exc
    return ledger


def _native_credits(charges, years, separate):
    # The preset uses [[0]] for inactive monthly credit fields. Cashloan
    # requires a full true-up matrix even when all payments are zero.
    checked = {}
    for name in ("true_up_credits_ym", "net_billing_credits_ym", "nm_dollars_applied_ym"):
        array = np.asarray(charges.get(name), dtype=object)
        if name != "true_up_credits_ym" and array.shape == (1, 1):
            if _number(array[0, 0], name) == 0:
                checked[name] = [[0.0]]
                continue
        if array.shape != (years + 1, 12):
            raise ValueError(f"{name} requires {years + 1} rows of 12 months including year zero")
        for (year, month), amount in np.ndenumerate(array):
            label = f"{name} operating year {year}, month {month + 1}"
            if _number(amount, label) != 0:
                if year == 0:
                    raise ValueError(f"{name} year zero must be zero")
                if separate:
                    raise ValueError(f"Ambiguous duplicate settlement: {label} is nonzero")
        checked[name] = array.astype(float).tolist()
    return checked


def cashloan(model_inputs: dict, hourly_ac_kw, annual_bill_differences, *,
             separate_settlement_credit=None) -> dict:
    """Use one non-leap representative year and reconciled yearly benefits.

    The third argument is the total including any separate settlement.
    Both annual vectors omit year zero. Native bill arrays include it.
    The caller supplies consistent monetary units and model assumptions.
    """
    parameters = model_inputs.get("FinancialParameters")
    if not isinstance(parameters, dict):
        raise ValueError("Cashloan requires FinancialParameters.analysis_period")
    years = _period(parameters.get("analysis_period"))
    gen = np.asarray(hourly_ac_kw, dtype=object)
    if gen.shape != (8760,) or any(_number(x, "8760 hourly kW samples") < 0 for x in gen):
        raise ValueError("Cashloan requires exactly 8760 nonnegative hourly kW samples")
    if model_inputs.get("Lifetime", {}).get("system_use_lifetime_output", 0):
        raise ValueError("Lifetime generation is unsupported in representative-year mode")
    if {"gen", "annual_energy_value"} & model_inputs.get("SystemOutput", {}).keys():
        raise ValueError("Pass generation and bill differences only once")
    charges = model_inputs.get("ChargesByMonth")
    if not isinstance(charges, dict) or not {"utility_bill_wo_sys", "utility_bill_w_sys"} <= charges.keys():
        raise ValueError("Cashloan requires both annual utility bills in ChargesByMonth")
    if annual_bill_differences is None:
        raise ValueError("Cashloan requires annual benefits")
    ledger = reconcile_annual_benefits(
        _annual(charges["utility_bill_wo_sys"], years, "utility_bill_wo_sys", year_zero=True),
        _annual(charges["utility_bill_w_sys"], years, "utility_bill_w_sys", year_zero=True),
        analysis_period=years, supplied_annual_benefit=annual_bill_differences,
        separate_settlement_credit=separate_settlement_credit,
    )
    # PySAM's native assign expects Python sequences. Do not rewrite caller arrays.
    checked_charges = dict(charges)
    checked_charges.update(_native_credits(charges, years, any(r.separate_settlement_credit for r in ledger)))
    checked_charges["utility_bill_wo_sys"] = [0.0] + [r.bill_without_pv for r in ledger]
    checked_charges["utility_bill_w_sys"] = [0.0] + [r.bill_with_pv for r in ledger]
    try:
        import PySAM.Cashloan as Cashloan
    except ImportError as exc:
        raise RuntimeError("Install bd-solarpv[finance] for Cashloan") from exc
    model = Cashloan.new()
    model.assign({**model_inputs, "ChargesByMonth": checked_charges})
    model.SystemOutput.gen = gen.astype(float).tolist()
    model.SystemOutput.annual_energy_value = [0.0] + [r.calculated_total_benefit for r in ledger]
    model.execute()
    return model.Outputs.export()
