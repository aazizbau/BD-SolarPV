"""Local file ingestion. All series use explicit half-open time intervals."""

import csv
import hashlib
import re
from collections.abc import Iterator
from io import BytesIO, TextIOWrapper
from pathlib import Path

import numpy as np
import pandas as pd

# Conservative software input limits, subject to future provider-specific
# and climatological quality-control policies.
MIN_AMBIENT_TEMP_C = -90.0
MAX_AMBIENT_TEMP_C = 60.0
# Provisional upper limit for the midpoint solar-position approximation.
MAX_WEATHER_INTERVAL = pd.Timedelta(hours=1)

_REQUIRED_COLUMNS = ("start", "end", "ghi", "dni", "dhi", "temp_air", "wind_speed")
_WEATHER_COLUMNS = (*_REQUIRED_COLUMNS, "load_kwh")


def _csv_lines(stream: TextIOWrapper) -> Iterator[str]:
    """Keep decoding and bare-quote errors attached to the active CSV record."""
    quoted = False
    for line in stream:
        if "\x00" in line:
            raise csv.Error("NUL byte (0x00) is not allowed")
        # Delay reporting a bad byte until csv.reader consumes its physical
        # line, even when TextIOWrapper has read ahead into subsequent rows.
        if not line.isascii() and re.search(r"[\udc80-\udcff]", line):
            raise csv.Error("invalid UTF-8 byte sequence")
        # csv.reader accepts bare quotes in unquoted fields even in strict mode.
        # A run of doubled quotes inside a quoted field leaves it open.
        # Track this across physical lines without splitting logical records.
        if '"' in line:
            for match in re.finditer(r'"+', line):
                if not quoted and match.start() and line[match.start() - 1] != ",":
                    raise csv.Error("unexpected quote in unquoted field")
                if len(match.group()) % 2:
                    quoted = not quoted
        yield line


def _validate_weather_header(header: list[str]) -> None:
    if not header:
        raise ValueError("Missing weather CSV header")
    positions = {}
    for position, name in enumerate(header, 1):
        if not name.strip():
            raise ValueError(f"Empty weather CSV column name at position {position}")
        if name != name.strip():
            raise ValueError(
                f"Whitespace around weather CSV column name {name!r} at position {position}"
            )
        key = name.casefold()
        if key in positions:
            raise ValueError(
                f"Duplicate weather CSV column {name!r} at positions {positions[key]} and {position}"
            )
        positions[key] = position
    for key, position in positions.items():
        if key in _WEATHER_COLUMNS and header[position - 1] != key:
            raise ValueError(
                f"Incorrect weather CSV column casing at position {position}. Expected {key!r}"
            )
    missing = [name for name in _REQUIRED_COLUMNS if name not in positions]
    if missing:
        raise ValueError("Missing required weather CSV columns: " + ", ".join(missing))


def _validate_weather_csv_structure(data: bytes) -> None:
    """Check raw names and logical record widths before pandas infers an index."""
    header = None
    record = 0
    try:
        with TextIOWrapper(
            BytesIO(data), encoding="utf-8-sig", errors="surrogateescape", newline=""
        ) as stream:
            reader = csv.reader(_csv_lines(stream), strict=True)
            header = next(reader, None)
            if header is None:
                raise ValueError("Weather CSV is empty")
            _validate_weather_header(header)
            for record, row in enumerate(reader, 1):
                if len(row) != len(header):
                    raise ValueError(
                        f"Weather CSV data record {record} contains {len(row)} fields. "
                        f"Expected {len(header)} fields."
                    )
            if not record:
                raise ValueError("Weather CSV contains no data records")
    except csv.Error as exc:
        location = "header" if header is None else f"data record {record + 1}"
        raise ValueError(f"Malformed weather CSV {location}: {exc}") from exc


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


def _validate_weather_intervals(frame: pd.DataFrame) -> None:
    """Normalise interval bounds to UTC and validate them before computing hours."""
    limit = f"Maximum supported duration is {MAX_WEATHER_INTERVAL // pd.Timedelta(minutes=1)} minutes."
    for col in ("start", "end"):
        text = frame[col].astype(str)
        offset = text.str.contains(r"(?:Z|[+-]\d\d:\d\d)$", na=False)
        parsed = pd.to_datetime(text, utc=True, format="ISO8601", errors="coerce")
        invalid = ~offset | parsed.isna()
        if invalid.any():
            i = int(invalid.argmax())
            reason = "invalid timestamp" if offset.iloc[i] else "missing explicit UTC offset"
            raise ValueError(
                f"Weather data record {i + 1}: {reason} in {col} "
                f"(start={frame.start.iloc[i]}, end={frame.end.iloc[i]}). "
                f"Duration unavailable. {limit}"
            )
        frame[col] = parsed

    duration = frame.end - frame.start
    previous_end = frame.end.shift()
    disconnected = previous_end.notna() & frame.start.ne(previous_end)
    invalid = (duration <= pd.Timedelta(0)) | (duration > MAX_WEATHER_INTERVAL) | disconnected
    if invalid.any():
        i = int(invalid.argmax())
        start, end, delta = frame.start.iloc[i], frame.end.iloc[i], duration.iloc[i]
        if delta == pd.Timedelta(0):
            reason = "zero duration"
        elif delta < pd.Timedelta(0):
            reason = "negative duration"
        elif delta > MAX_WEATHER_INTERVAL:
            reason = "unsupported duration"
        elif ((frame.start.iloc[:i] == start) & (frame.end.iloc[:i] == end)).any():
            reason = "duplicate interval"
        elif start < frame.start.iloc[i - 1]:
            reason = "interval out of order"
        elif start < previous_end.iloc[i]:
            reason = "overlapping intervals"
        else:
            reason = "gap between intervals"
        if disconnected.iloc[i]:
            reason += f" (previous end={previous_end.iloc[i].isoformat()})"
        raise ValueError(
            f"Weather data record {i + 1}: {reason}. Start={start.isoformat()}, "
            f"end={end.isoformat()}, duration={delta}. {limit} "
            "Supply contiguous hourly or sub-hourly interval-mean weather data."
        )
    frame["hours"] = duration.dt.total_seconds() / 3600


def read_weather(directory: Path, spec: dict) -> tuple[pd.DataFrame, str]:
    data = (directory / spec["file"]).read_bytes()
    return _parse_weather(data, spec)


def _parse_weather(data: bytes, spec: dict) -> tuple[pd.DataFrame, str]:
    digest = hashlib.sha256(data).hexdigest()
    if spec.get("sha256", digest) != digest:
        raise ValueError("Weather SHA-256 mismatch")
    _validate_weather_csv_structure(data)
    # Read temperature as text so boolean columns cannot become numeric 0/1.
    frame = pd.read_csv(
        BytesIO(data), dtype={"temp_air": str}, usecols=lambda name: name in _WEATHER_COLUMNS
    )
    fields = [name for name in _WEATHER_COLUMNS[2:] if name in frame]
    frame = frame[["start", "end", *fields]].copy()
    _validate_weather_intervals(frame)
    for col in fields:
        if col == "temp_air":
            frame[col] = _validate_ambient_temperature(frame[col], data)
            continue
        if pd.api.types.is_bool_dtype(frame[col]):
            raise ValueError(f"Expected numeric {col}")
        # Integer text beyond uint64 can still represent finite kWh. Request
        # floating fallback for load and reject every parse failure below.
        values = pd.to_numeric(frame[col], errors="coerce" if col == "load_kwh" else "raise")
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(f"Invalid or missing {col}")
        frame[col] = values
    return frame, digest
