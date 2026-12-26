"""Rank comparable pre-aggregated districts, retaining unscored rows."""

from decimal import Decimal, InvalidOperation
from numbers import Integral, Real
from pathlib import Path
from unicodedata import normalize

import numpy as np
import pandas as pd


def _identifier(value, column):
    if isinstance(value, (str, Integral)) and not isinstance(value, (bool, np.bool_)):
        text = str(value)
        if (text and text == text.strip() and text.casefold() not in {"true", "false"}
                and "\x00" not in text):
            return text
    raise ValueError(f"Invalid {column} identifier: expected unpadded text or an integer")


def _period(value):
    text = _identifier(value, "year")
    if text.upper() == "TMY":
        return "TMY"
    if len(text) == 4 and text.isascii() and text.isdigit() and int(text) > 0:
        return text if text.startswith("0") else int(text)
    raise ValueError("Expected a four-digit calendar year or TMY")


def _number(value, column, *, fraction=False, allow_missing=True):
    """Validate a scalar before pandas can coerce Boolean or missing values."""
    expected = "a fraction in [0, 1]" if fraction else "a finite nonnegative number"
    message = f"Invalid {column}: expected {expected}"
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(message)
    if value is None or value is pd.NA or (
        isinstance(value, (float, np.floating)) and np.isnan(value)
    ) or (isinstance(value, str) and value == ""):
        if not allow_missing:
            raise ValueError(f"Missing {column}")
        return np.nan

    if isinstance(value, str):
        # Check bounds before rounding a decimal token to binary floating point.
        if "_" in value:
            raise ValueError(message)
        try:
            value = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError(message) from exc
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError(message)
    elif not isinstance(value, Real):
        raise ValueError(message)
    if value < 0 or (fraction and value > 1):
        raise ValueError(message)
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(message) from exc
    if not np.isfinite(number) or (number == 0 and value != 0):
        raise ValueError(message)
    if not fraction and value == int(value):
        return int(value)
    return number


def rank_districts(data: str | Path | pd.DataFrame, metric: str = "reference_yield",
                   min_coverage: float = 0.9) -> pd.DataFrame:
    """Rank one scenario and calendar year or TMY, keeping ineligible rows."""
    metric = metric.replace("-", "_")
    if metric not in {"reference_yield", "rooftop_yield", "capacity_mwp", "energy_gwh"}:
        raise ValueError("Unknown district metric")
    min_coverage = _number(min_coverage, "min_coverage", fraction=True, allow_missing=False)
    # Keep codes and period tokens intact until the same checks run for both inputs.
    table = data if isinstance(data, pd.DataFrame) else pd.read_csv(
        data, dtype=str, keep_default_na=False, engine="python"
    )
    keys = ["district", "year", "scenario", "coverage", metric]
    if not set(keys).issubset(table) or table.empty:
        raise ValueError("Expected district, year, scenario, coverage and metric")
    table = table[keys].copy()
    table["district"] = [_identifier(v, "district") for v in table.district]
    canonical = [normalize("NFC", v.casefold()) for v in table.district]
    if len(set(canonical)) != len(table):
        raise ValueError("District identifiers must be unique")
    table["year"] = [_period(v) for v in table.year]
    table["scenario"] = [normalize("NFC", _identifier(v, "scenario")) for v in table.scenario]
    if table.year.nunique() != 1 or table.scenario.nunique() != 1:
        raise ValueError("Use the same year and scenario for every district")
    table[metric] = [_number(v, metric) for v in table[metric]]
    table["coverage"] = [_number(v, "coverage", fraction=True) for v in table.coverage]
    values = table[metric].where(table.coverage.ge(min_coverage) & table.coverage.gt(0))
    count = int(values.count())
    table["ranked_count"] = count
    table["rank"] = values.rank(ascending=False, method="average")
    table["score"] = 100 * (values.rank() - 1) / (count - 1) if count > 1 else np.nan
    return table.sort_values(["rank", "district"], na_position="last")
