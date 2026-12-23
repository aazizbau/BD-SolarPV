"""Interval energy accounting and illustrative flat-rate comparisons."""

import math
from numbers import Real

import numpy as np
from pandas.api.types import is_bool_dtype, is_complex_dtype, is_numeric_dtype


def _finite(value, name):
    if not math.isfinite(value):
        raise ValueError(f"{name} exceeds the finite numeric range")
    return value


def _total(values, name):
    # Convert before summation to avoid signed and unsigned integer wraparound.
    try:
        return _finite(math.fsum(values), name)
    except OverflowError as exc:
        raise ValueError(f"{name} total exceeds the finite numeric range") from exc


def _energy(column):
    dtype = column.dtype
    if not is_numeric_dtype(dtype) or is_bool_dtype(dtype) or is_complex_dtype(dtype):
        raise ValueError(f"Expected numeric {column.name} in kWh")
    values = column.to_numpy(dtype=float, na_value=np.nan)
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError(f"Expected finite nonnegative {column.name} in kWh")
    return values


def _rate(rates, name):
    value = rates.get(name) if isinstance(rates, dict) else None
    message = f"Expected finite nonnegative {name} in BDT/kWh"
    if not isinstance(value, Real) or isinstance(value, bool):
        raise ValueError(message)
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError(message) from exc
    if not math.isfinite(value) or value < 0:
        raise ValueError(message)
    return value


def balance(frame, rates):
    generation = _energy(frame.ac_kwh)
    _total(generation, "ac_kwh")
    if "load_kwh" not in frame:
        if rates is not None:
            raise ValueError("Rates require interval load_kwh")
        return {"billing": "unavailable"}
    load = _energy(frame.load_kwh)
    used = np.minimum(generation, load)
    flows = {"self_use_kwh": used, "import_kwh": load - used,
             "export_kwh": generation - used}
    totals = {"load_kwh": _total(load, "load_kwh")}
    for name, values in flows.items():
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(f"Invalid interval {name}")
        totals[name] = _total(values, name)
    for name, values in flows.items():
        frame[name] = values
    if rates is None:
        return dict(totals, billing="unavailable")
    buy = _rate(rates, "import_bdt_kwh")
    sell = _rate(rates, "export_bdt_kwh")
    before = _finite(totals["load_kwh"] * buy, "before_bdt")
    charge = _finite(totals["import_kwh"] * buy, "import charge")
    credit = _finite(totals["export_kwh"] * sell, "export credit")
    after = _finite(charge - credit, "after_bdt")
    # Algebraically before - after, without subtracting nearly equal bills.
    avoided = _finite(totals["self_use_kwh"] * buy, "avoided purchases")
    savings = _finite(avoided + credit, "savings_bdt")
    return dict(totals, billing="illustrative_flat_rates", before_bdt=before,
                after_bdt=after, savings_bdt=savings)
