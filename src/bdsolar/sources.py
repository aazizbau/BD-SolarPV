"""Local file ingestion. All series use explicit half-open time intervals."""

import hashlib
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd


def read_weather(directory: Path, spec: dict) -> tuple[pd.DataFrame, str]:
    data = (directory / spec["file"]).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if spec.get("sha256", digest) != digest:
        raise ValueError("Weather SHA-256 mismatch")
    frame = pd.read_csv(BytesIO(data))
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
        if pd.api.types.is_bool_dtype(frame[col]):
            raise ValueError(f"Expected numeric {col}")
        values = pd.to_numeric(frame[col], errors="raise")
        if not np.isfinite(values).all() or (col != "temp_air" and (values < 0).any()):
            raise ValueError(f"Invalid or missing {col}")
        frame[col] = values
    return frame, digest
