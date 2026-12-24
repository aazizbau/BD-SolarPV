"""Normalize saved USD-native Cashloan results without loading PySAM."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import math
from numbers import Real
from typing import Literal, TypedDict

from . import __version__
from .finance import _number, _period


@dataclass(frozen=True)
class ExchangeRate:
    """One constant BDT per USD assumption with an ISO calendar date."""

    bdt_per_usd: float
    effective_date: str
    source: str


class Metric(TypedDict):
    value: float | list[float] | None
    unit: str
    native_unit: str
    status: Literal["available", "missing", "unavailable"]
    reason: str | None


def _text(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} requires nonempty text")
    return value.strip()


def _conversion(currency: str, rate: ExchangeRate | None) -> tuple[float, dict | None]:
    if currency == "USD":
        if rate is not None:
            raise ValueError("USD reporting does not use an exchange rate")
        return 1.0, None
    if currency != "BDT" or not isinstance(rate, ExchangeRate):
        raise ValueError("Choose USD or supply an ExchangeRate for BDT")
    factor = _number(rate.bdt_per_usd, "BDT per USD")
    if factor <= 0:
        raise ValueError("BDT per USD must be positive")
    effective = date.fromisoformat(_text(rate.effective_date, "effective_date"))
    return factor, {
        "direction": "BDT per USD", "value": factor,
        "effective_date": effective.isoformat(), "source": _text(rate.source, "source"),
    }


def financial_report(
    outputs: Mapping[str, object], *, native_currency: Literal["USD"],
    reporting_currency: Literal["USD", "BDT"], analysis_period: int,
    exchange_rate: ExchangeRate | None = None, engine_version: str | None = None,
    base_year: int | None = None, price_basis: str | None = None,
    assumptions: tuple[str, ...] = (),
) -> dict:
    """Return strict JSON-ready metrics for a declared USD-native Cashloan run.

    Supply the original engine version when known. Annual arrays include index
    zero. Missing keys are distinct from undefined returns and paybacks.
    Invalid supplied results raise ValueError. No display rounding is applied.
    """
    if not isinstance(outputs, Mapping) or native_currency != "USD":
        raise ValueError("Expected a USD-native Cashloan output mapping")
    years = _period(analysis_period)
    factor, fx = _conversion(reporting_currency, exchange_rate)
    if base_year is not None and (type(base_year) is not int or not 1 <= base_year <= 9999):
        raise ValueError("base_year must be a calendar year")
    if not isinstance(assumptions, (tuple, list)):
        raise ValueError("Supply assumptions as a list or tuple of strings")
    warnings = []
    if base_year is None or price_basis is None:
        warnings.append("Monetary base year or price basis unspecified.")
    if fx:
        warnings.append("Constant FX across all years. Model tax and financing rules unchanged.")

    metrics: dict[str, Metric] = {}
    for name, unit in {
        "npv": "USD", "irr": "%", "payback": "years", "discounted_payback": "years",
        "lcoe_nom": "US cents/kWh", "lcoe_real": "US cents/kWh",
        "cf_after_tax_cash_flow": "USD", "cf_energy_value": "USD", "cf_energy_net": "kWh",
    }.items():
        reported = {"USD": reporting_currency, "US cents/kWh": f"{reporting_currency}/kWh"}
        metric: Metric = {
            "native_unit": unit, "unit": reported.get(unit, unit),
            "value": None, "status": "available", "reason": None,
        }
        metrics[name] = metric
        if name not in outputs:
            metric.update(status="missing", reason="Output key absent.")
            continue
        raw = outputs[name]
        if name in ("irr", "payback", "discounted_payback") and (
            (isinstance(raw, Real) and raw != raw)
            or (isinstance(raw, Decimal) and raw.is_nan())
        ):
            metric.update(status="unavailable", reason="Cashloan returned NaN.")
            continue
        annual = name.startswith("cf_")
        if annual and (not isinstance(raw, (list, tuple)) or len(raw) != years + 1):
            raise ValueError(f"{name} requires year zero and {years} operating years")
        values = []
        for i, item in enumerate(raw if annual else [raw]):
            label = f"{name}[{i}]" if annual else name
            value = _number(item, label)
            if unit == "US cents/kWh":
                value /= 100
            if unit in reported:
                value = _number(value * factor, f"{label} converted amount")
            values.append(value)
        metric["value"] = values if annual else values[0]

    return {
        "software_version": __version__, "engine": "PySAM.Cashloan",
        "engine_version": None if engine_version is None else _text(engine_version, "version"),
        "native_currency": native_currency, "reporting_currency": reporting_currency,
        "exchange_rate": fx, "analysis_period": years, "years": list(range(years + 1)),
        "base_year": base_year,
        "price_basis": None if price_basis is None else _text(price_basis, "price_basis"),
        "assumptions": [_text(item, "assumption") for item in assumptions],
        "warnings": warnings, "metrics": metrics,
    }
