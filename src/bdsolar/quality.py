"""Shortwave consistency screening adapted for interval-mean measurements."""

import numpy as np
import pandas as pd

DEFAULT_MODE = "warn"
HORIZON_DEG = 90.0
BAND_LIMIT_DEG = 75.0
MIN_COMPONENT_SUM = 50.0
LOW_ZENITH_RATIO = (0.92, 1.08)
HIGH_ZENITH_RATIO = (0.85, 1.15)
ABSOLUTE_WARNING = 100.0
# Allow a few floating-point rounding steps in projected sums and ratios.
ROUND_OFF = 8 * np.finfo(float).eps


def irradiance_quality(
    weather: pd.DataFrame, zenith: np.ndarray, horizon_crossing: np.ndarray
) -> pd.DataFrame:
    """Screen validated W/m² means using midpoint apparent zenith in degrees.

    Inputs are positional. A defined ratio is retained even when the relative
    comparison is excluded. Only ordinary daylight can trigger a failure.
    """
    ghi, dni, dhi = (weather[key].to_numpy(dtype=float) for key in ("ghi", "dni", "dhi"))
    z = np.asarray(zenith, dtype=float)
    crossing = np.asarray(horizon_crossing, dtype=bool)
    if z.shape != ghi.shape or crossing.shape != ghi.shape or not np.isfinite(z).all():
        raise ValueError("Expected a finite zenith and a crossing flag for each weather record")

    night = z >= HORIZON_DEG
    # At exactly 90 degrees cos(pi/2) has a small positive numerical residual.
    mu = np.where(night, 0.0, np.maximum(0.0, np.cos(np.radians(z))))
    with np.errstate(over="ignore"):
        total = dhi + dni * mu
        ratio = np.divide(ghi, total, out=np.full_like(ghi, np.nan), where=total > 0)
    if not np.isfinite(total).all():
        raise ValueError("Irradiance component sum exceeds numeric range")
    ratio[~np.isfinite(ratio)] = np.nan

    ordinary = ~night & ~crossing
    zero_ghi = ordinary & (ghi == 0) & ((dhi > 0) | ((dni > 0) & (mu > 0)))
    no_components = ordinary & (ghi > MIN_COMPONENT_SUM) & (total == 0)
    failed = zero_ghi | no_components
    low = total <= MIN_COMPONENT_SUM * (1 + ROUND_OFF)
    evaluate = ordinary & ~failed & ~low
    lower = np.where(z < BAND_LIMIT_DEG, LOW_ZENITH_RATIO[0], HIGH_ZENITH_RATIO[0])
    upper = np.where(z < BAND_LIMIT_DEG, LOW_ZENITH_RATIO[1], HIGH_ZENITH_RATIO[1])
    outside = evaluate & ((ratio < lower - ROUND_OFF) | (ratio > upper + ROUND_OFF))

    status = np.select(
        [failed, outside, evaluate], ["FAIL", "WARN", "PASS"], default="NOT_EVALUATED"
    )
    reasons = np.select(
        [crossing, night, zero_ghi, no_components, low, outside],
        ["horizon_crossing", "nighttime", "zero_ghi_with_positive_components",
         "positive_ghi_without_components", "low_irradiance", "ratio_outside_tolerance"],
        default="consistent",
    )
    return pd.DataFrame({
        "component_sum_w_m2": total,
        "closure_error_w_m2": ghi - total,
        "closure_ratio": ratio,
        "irradiance_qc": status,
        "irradiance_qc_reason": reasons,
    }, index=weather.index)


def enforce_strict(weather: pd.DataFrame, quality: pd.DataFrame, zenith: np.ndarray) -> None:
    """Report the first rejected logical CSV record before computing power."""
    rejected = quality.irradiance_qc.isin(["WARN", "FAIL"])
    if not rejected.any():
        return
    i = int(rejected.argmax())
    row, qc = weather.iloc[i], quality.iloc[i]
    lo, hi = LOW_ZENITH_RATIO if zenith[i] < BAND_LIMIT_DEG else HIGH_ZENITH_RATIO
    ratio = "unavailable" if pd.isna(qc.closure_ratio) else f"{qc.closure_ratio:.12g}"
    raise ValueError(
        f"Weather data record {i + 1}: irradiance QC {qc.irradiance_qc} "
        f"({qc.irradiance_qc_reason}). start={row.start.isoformat()}, end={row.end.isoformat()}. "
        f"GHI={row.ghi}, DNI={row.dni}, DHI={row.dhi}, "
        f"component sum={qc.component_sum_w_m2:.12g} W/m², zenith={zenith[i]:.8g}°, "
        f"ratio={ratio}. Expected {lo} to {hi} inclusive for component sums above "
        f"{MIN_COMPONENT_SUM:g} W/m². Explicit contradictions take precedence."
    )


def quality_counts(status: pd.Series) -> dict:
    counts = status.value_counts()
    total = len(status)
    passed, warned, failed, excluded = (
        int(counts.get(key, 0)) for key in ("PASS", "WARN", "FAIL", "NOT_EVALUATED")
    )
    if passed + warned + failed + excluded != total:
        raise ValueError("Unrecognised irradiance QC classification")
    return {
        "total": total, "passed": passed, "warned": warned, "failed": failed,
        "not_evaluated": excluded, "evaluated_fraction": (passed + warned + failed) / total,
    }


def quality_provenance(mode: str) -> dict:
    return {
        "mode": mode,
        "method": "bdsolar.shortwave_closure.v1",
        "reference": "Long and Dutton, BSRN Global Network recommended QC tests, V2.0, p. 3",
        "geometry": "Interval means with midpoint apparent zenith and endpoint horizon flags",
        "thresholds": {
            "minimum_component_sum_exclusive_w_m2": MIN_COMPONENT_SUM,
            "zenith_split_deg": BAND_LIMIT_DEG,
            "horizon_deg": HORIZON_DEG,
            "below_split_ratio": list(LOW_ZENITH_RATIO),
            "at_or_above_split_ratio": list(HIGH_ZENITH_RATIO),
            "absolute_warning_w_m2": ABSOLUTE_WARNING,
        },
        "limitations": (
            "Provisional BD-SolarPV contradiction rules. Night and horizon crossings excluded. "
            "Midpoint projection cannot resolve within-interval variability. "
            "Partial BSRN adaptation without field validation."
        ),
    }
