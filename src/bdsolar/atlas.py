"""Rank comparable pre-aggregated districts, retaining unscored rows."""

from pathlib import Path

import numpy as np
import pandas as pd


def rank_districts(data: str | Path | pd.DataFrame, metric: str = "reference_yield",
                   min_coverage: float = 0.9) -> pd.DataFrame:
    metric = metric.replace("-", "_")
    if metric not in {"reference_yield", "rooftop_yield", "capacity_mwp", "energy_gwh"}:
        raise ValueError("Unknown district metric")
    if not 0 <= min_coverage <= 1:
        raise ValueError("Coverage threshold must be between 0 and 1")
    table = data.copy() if isinstance(data, pd.DataFrame) else pd.read_csv(
        data, dtype={"district": str}
    )
    keys = ["district", "year", "scenario", "coverage", metric]
    if not set(keys).issubset(table) or table.empty:
        raise ValueError("Expected district, year, scenario, coverage and metric")
    table = table[keys].copy()
    if table.district.isna().any() or table.district.duplicated().any():
        raise ValueError("District identifiers must be present and unique")
    for key in ("year", "scenario"):
        if table[key].isna().any() or table[key].nunique() != 1:
            raise ValueError("Use the same year and scenario for every district")
    for key in (metric, "coverage"):
        table[key] = pd.to_numeric(table[key])
        valid = table[key].dropna()
        if not np.isfinite(valid).all() or (valid < 0).any():
            raise ValueError(f"Invalid {key}")
    if (table.coverage > 1).any():
        raise ValueError("Coverage must be a fraction")
    values = table[metric].where(table.coverage.ge(min_coverage) & table.coverage.gt(0))
    count = int(values.count())
    table["ranked_count"] = count
    table["rank"] = values.rank(ascending=False, method="average")
    table["score"] = 100 * (values.rank() - 1) / (count - 1) if count > 1 else np.nan
    return table.sort_values(["rank", "district"], na_position="last")
