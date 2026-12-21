"""Local file ingestion. All series use explicit half-open time intervals."""

import hashlib
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd

# Conservative software input limits, subject to future provider-specific
# and climatological quality-control policies.
MIN_AMBIENT_TEMP_C = -90.0
MAX_AMBIENT_TEMP_C = 60.0


def _validate_ambient_temperature(raw: pd.Series, data: bytes) -> pd.Series:
    values = pd.to_numeric(raw, errors="coerce")
    valid = values.between(MIN_AMBIENT_TEMP_C, MAX_AMBIENT_TEMP_C).fillna(False)
    if valid.all():
        return values

    position = int(valid.argmin())
    # Only re-read on failure. Default CSV parsing merges literal NaN and
    # blank fields, but the diagnostic should distinguish the original tokens.
    token = pd.read_csv(
        BytesIO(data), usecols=["temp_air"], dtype=str, keep_default_na=False,
        nrows=position + 1,
    )["temp_air"].iloc[position]
    text = token.strip().lower()
    if not text:
        reason = "missing value"
    elif text in {"true", "false"}:
        reason = "boolean value"
    elif text.lstrip("+-") in {"nan", "inf", "infinity"}:
        reason = "non-finite value"
    elif pd.isna(values.iloc[position]):
        reason = "non-numeric value"
    else:
        reason = "outside supported range"
    raise ValueError(
        f"Invalid temp_air at data record {position + 1}: {token!r} ({reason}). "
        f"Expected a finite ambient temperature in degrees Celsius between "
        f"{MIN_AMBIENT_TEMP_C:g} and {MAX_AMBIENT_TEMP_C:g} inclusive."
    )


def read_weather(directory: Path, spec: dict) -> tuple[pd.DataFrame, str]:
    data = (directory / spec["file"]).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if spec.get("sha256", digest) != digest:
        raise ValueError("Weather SHA-256 mismatch")
    # Read temperature as text so boolean columns cannot become numeric 0/1.
    frame = pd.read_csv(BytesIO(data), dtype={"temp_air": str})
    fields = ["ghi", "dni", "dhi", "temp_air", "wind_speed"]
    if "load_kwh" in frame:
        fields.append("load_kwh")
    if frame.empty or not set(["start", "end", *fields]).issubset(frame):
        raise ValueError("Weather requires start, end and " + ", ".join(fields))
    frame = frame[["start", "end", *fields]].copy()
    for col in ("start", "end"):
        if not frame[col].astype(str).str.contains(r"(?:Z|[+-]\d\d:\d\d)$").all():
            raise ValueError("Weather timestamps require an explicit UTC offset")
        frame[col] = pd.to_datetime(frame[col], utc=True, format="ISO8601")
    frame["hours"] = (frame.end - frame.start).dt.total_seconds() / 3600
    if (frame.hours <= 0).any() or (frame.start != frame.end.shift()).iloc[1:].any():
        raise ValueError("Weather intervals must be positive and contiguous")
    for col in fields:
        if col == "temp_air":
            frame[col] = _validate_ambient_temperature(frame[col], data)
            continue
        if pd.api.types.is_bool_dtype(frame[col]):
            raise ValueError(f"Expected numeric {col}")
        values = pd.to_numeric(frame[col], errors="raise")
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(f"Invalid or missing {col}")
        frame[col] = values
    return frame, digest
