"""Rank comparable pre-aggregated districts, retaining unscored rows."""

import csv
from decimal import Decimal, InvalidOperation
from numbers import Integral, Real
from pathlib import Path
from unicodedata import normalize

import numpy as np
import pandas as pd

from .sources import _csv_lines


def _validate_columns(columns):
    seen = set()
    for position, name in enumerate(columns, 1):
        if (not isinstance(name, str) or not name.strip() or name != name.strip()
                or "\x00" in name):
            raise ValueError(f"Invalid district column name at position {position}")
        key = normalize("NFC", name.casefold())
        if key in seen:
            raise ValueError(f"Duplicate district column {name!r} at position {position}")
        seen.add(key)


def _read_district_csv(path):
    """Parse once so pandas cannot rename headers or infer an implicit index."""
    header = None
    rows = []
    try:
        with Path(path).open(encoding="utf-8-sig", errors="surrogateescape", newline="") as stream:
            reader = csv.reader(_csv_lines(stream), strict=True)
            header = next(reader, None)
            if not header:
                raise ValueError("Missing district CSV header")
            _validate_columns(header)
            for record, row in enumerate(reader, 1):
                if len(row) != len(header):
                    raise ValueError(
                        f"District CSV data record {record} contains {len(row)} fields. "
                        f"Expected {len(header)} fields."
                    )
                rows.append(row)
    except csv.Error as exc:
        location = "header" if header is None else f"data record {len(rows) + 1}"
        raise ValueError(f"Malformed district CSV {location}: {exc}") from exc
    return pd.DataFrame(rows, columns=header)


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
        return None if fraction else np.nan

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
    if fraction:
        # Compare floats by their printed decimal value, never by a tolerance.
        if isinstance(value, (float, np.floating)):
            return Decimal(str(value))
        if isinstance(value, Integral):
            return Decimal(int(value))
        return value
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(message) from exc
    if not np.isfinite(number) or (number == 0 and value != 0):
        raise ValueError(message)
    if value == int(value):
        return int(value)
    return number


def rank_districts(data: str | Path | pd.DataFrame, metric: str = "reference_yield",
                   min_coverage: float = 0.9) -> pd.DataFrame:
    """Rank one scenario and calendar year or TMY, keeping ineligible rows."""
    metric = metric.replace("-", "_")
    if metric not in {"reference_yield", "rooftop_yield", "capacity_mwp", "energy_gwh"}:
        raise ValueError("Unknown district metric")
    min_coverage = _number(min_coverage, "min_coverage", fraction=True, allow_missing=False)
    if isinstance(data, pd.DataFrame):
        _validate_columns(data.columns)
        for name, column in data.items():
            if any(isinstance(v, str) and "\x00" in v for v in column):
                raise ValueError(f"NUL character in district column {name!r}")
        table = data
    else:
        table = _read_district_csv(data)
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
    coverage = [_number(v, "coverage", fraction=True) for v in table.coverage.array]
    eligible = [v is not None and v > 0 and v >= min_coverage for v in coverage]
    table["coverage"] = [float(v) if v is not None else np.nan for v in coverage]
    values = table[metric].where(eligible)
    count = int(values.count())
    table["ranked_count"] = count
    table["rank"] = values.rank(ascending=False, method="average")
    table["score"] = 100 * (values.rank() - 1) / (count - 1) if count > 1 else np.nan
    return table.sort_values(["rank", "district"], na_position="last")
