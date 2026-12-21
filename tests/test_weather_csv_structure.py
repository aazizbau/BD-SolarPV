"""SCI-002 structural checks on temporary variants of the Dhaka weather CSV."""

import csv
import hashlib
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from bdsolar import api, sources
from bdsolar.cli import main

DEMO = Path(__file__).resolve().parents[1] / "examples" / "dhaka.json"
COLUMNS = ("start", "end", "ghi", "dni", "dhi", "temp_air", "wind_speed", "load_kwh")


@pytest.fixture
def rows():
    with DEMO.with_name("demo.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.reader(stream))


@pytest.fixture
def project(tmp_path):
    path = tmp_path / "dhaka.json"
    path.write_bytes(DEMO.read_bytes())
    return path


def write_csv(tmp_path, rows, *, ending="\n", bom=False, final=True, quoting=csv.QUOTE_MINIMAL):
    path = tmp_path / "demo.csv"
    with path.open("w", encoding="utf-8-sig" if bom else "utf-8", newline="") as stream:
        csv.writer(stream, lineterminator=ending, quoting=quoting).writerows(rows)
    if not final:
        path.write_bytes(path.read_bytes().removesuffix(ending.encode()))
    return path


def read(tmp_path):
    return sources.read_weather(tmp_path, {"file": "demo.csv"})


@pytest.mark.parametrize("column", COLUMNS)
@pytest.mark.parametrize("first", [True, False])
def test_conflicting_duplicates_in_both_orders(tmp_path, rows, column, first):
    index = rows[0].index(column)
    position = 0 if first else len(rows[0])
    rows[0].insert(position, column)
    for row in rows[1:]:
        row.insert(position, "999")
    write_csv(tmp_path, rows)
    left, right = (1, index + 2) if first else (index + 1, 9)
    with pytest.raises(ValueError, match=rf"Duplicate weather CSV column '{column}'.*positions {left} and {right}"):
        read(tmp_path)


@pytest.mark.parametrize("names", [
    ("note", "note"), ("Note", "NOTE"), ("Straße", "STRASSE"), ("ghi", "GHI"),
])
def test_casefold_duplicates(tmp_path, rows, names):
    if names[0] == "ghi":
        rows[0][2] = "irradiance_note"
    for i, row in enumerate(rows):
        row.extend(names if i == 0 else ["1", "2"])
    write_csv(tmp_path, rows)
    with pytest.raises(ValueError, match="Duplicate.*positions 9 and 10"):
        read(tmp_path)


@pytest.mark.parametrize("name", ["", "   ", "\t", " note", "note "])
def test_invalid_metadata_header(tmp_path, rows, name):
    for i, row in enumerate(rows):
        row.insert(3, name if i == 0 else "x")
    write_csv(tmp_path, rows)
    with pytest.raises(ValueError, match="column name.*position 4"):
        read(tmp_path)


@pytest.mark.parametrize("missing", [(key,) for key in COLUMNS[:-1]] + [("ghi", "dni")])
def test_missing_columns(tmp_path, rows, missing):
    keep = [i for i, name in enumerate(rows[0]) if name not in missing]
    write_csv(tmp_path, [[row[i] for i in keep] for row in rows])
    with pytest.raises(ValueError, match="Missing required weather CSV columns: " + ", ".join(missing)):
        read(tmp_path)


@pytest.mark.parametrize("column", COLUMNS)
def test_recognised_column_casing(tmp_path, rows, column):
    index = rows[0].index(column)
    rows[0][index] = column.upper()
    write_csv(tmp_path, rows)
    with pytest.raises(ValueError, match=rf"position {index + 1}.*{column}"):
        read(tmp_path)


@pytest.mark.parametrize("kind, diagnostic", [
    ("empty", "empty"), ("no_header", "Missing required"), ("blank_header", "header"),
    ("header_only", "no data records"),
])
def test_missing_header_or_data(tmp_path, rows, kind, diagnostic):
    variants = {"empty": [], "no_header": rows[3:], "blank_header": [[], *rows[1:]],
                "header_only": rows[:1]}
    write_csv(tmp_path, variants[kind])
    with pytest.raises(ValueError, match=diagnostic):
        read(tmp_path)


@pytest.mark.parametrize("record", [1, 2, 3])
@pytest.mark.parametrize("change, width", [
    ("short", 7), ("extra", 9), ("delimiter", 9), ("blank", 0),
])
def test_record_width(tmp_path, rows, record, change, width):
    if change == "short":
        rows[record].pop()
    elif change == "blank":
        rows[record] = []
    else:
        rows[record].append("extra" if change == "extra" else "")
    write_csv(tmp_path, rows)
    with pytest.raises(ValueError, match=rf"data record {record} contains {width} fields.*Expected 8"):
        read(tmp_path)


@pytest.mark.parametrize("position", [0, 8])
def test_all_rows_too_wide(tmp_path, rows, position):
    for row in rows[1:]:
        row.insert(position, "unexpected")
    write_csv(tmp_path, rows)
    with pytest.raises(ValueError, match="data record 1 contains 9 fields.*Expected 8"):
        read(tmp_path)


def test_missing_metadata_after_multiline_record(tmp_path, rows):
    rows[0].append("note")
    rows[1].append("first line\nsecond line")
    rows[3].append("")
    write_csv(tmp_path, rows)
    with pytest.raises(ValueError, match="data record 2 contains 8 fields.*Expected 9"):
        read(tmp_path)


@pytest.mark.parametrize("bad", [b'"unfinished', b'"closed"extra', b'bare"quote'])
def test_malformed_quoting(tmp_path, rows, bad):
    rows[0].append("note")
    rows[1].append("line one\nline two")
    path = write_csv(tmp_path, rows[:3], final=False)
    path.write_bytes(path.read_bytes() + b"," + bad)
    with pytest.raises(ValueError, match="Malformed weather CSV.*data record 2"):
        read(tmp_path)


def test_invalid_utf8(tmp_path, rows):
    path = write_csv(tmp_path, rows)
    path.write_bytes(path.read_bytes().replace(b"740", b"\xff"))
    with pytest.raises(ValueError, match="data record 1.*UTF-8"):
        read(tmp_path)


@pytest.mark.parametrize("ending", ["\n", "\r\n"])
@pytest.mark.parametrize("bom", [False, True])
@pytest.mark.parametrize("final", [False, True])
def test_reordered_quoted_metadata(tmp_path, rows, project, ending, bom, final):
    for i, row in enumerate(rows):
        row.reverse()
        row.extend(["station", "note"] if i == 0 else ["ঢাকা, BD", 'line "one"\nline two'])
    path = write_csv(tmp_path, rows, ending=ending, bom=bom, final=final, quoting=csv.QUOTE_ALL)
    result = api.simulate(project)
    original = api.simulate(DEMO)
    assert result.summary == original.summary
    assert result.intervals.equals(original.intervals)
    assert result.provenance["weather_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()


def test_optional_load_omitted(tmp_path, rows):
    write_csv(tmp_path, [row[:-1] for row in rows])
    frame, _ = read(tmp_path)
    assert "load_kwh" not in frame
    assert len(frame) == 3


def test_structure_before_pandas_and_production(tmp_path, rows, project, monkeypatch):
    rows[0].append("load_kwh")
    for row in rows[1:]:
        row.append("999")
    write_csv(tmp_path, rows)
    parse = Mock(side_effect=AssertionError("pandas received invalid CSV"))
    produce = Mock(side_effect=AssertionError("PV received invalid CSV"))
    monkeypatch.setattr(sources.pd, "read_csv", parse)
    monkeypatch.setattr(api, "production", produce)
    with pytest.raises(ValueError, match="Duplicate"):
        api.simulate(project)
    parse.assert_not_called()
    produce.assert_not_called()


def test_checksum_precedes_structure(tmp_path):
    (tmp_path / "demo.csv").write_bytes(b"\xff")
    with pytest.raises(ValueError, match="Weather SHA-256 mismatch"):
        sources.read_weather(tmp_path, {"file": "demo.csv", "sha256": "0" * 64})


@pytest.mark.parametrize("bad, reason", [("", "missing"), ("-999", "outside")])
def test_temperature_keeps_logical_record_number(tmp_path, rows, bad, reason):
    rows[2][5] = bad
    for i, row in enumerate(rows):
        row.append("note" if i == 0 else "multiple\nlines")
    write_csv(tmp_path, rows)
    with pytest.raises(ValueError, match=rf"temp_air at data record 2:.*{reason}.*Celsius"):
        read(tmp_path)


@pytest.mark.parametrize("malformed", ["duplicate", "quoting", "width", "encoding"])
def test_cli_json(tmp_path, rows, project, capsys, malformed):
    if malformed == "duplicate":
        rows[0][-1] = "ghi"
    elif malformed == "width":
        rows[2].append("")
    path = write_csv(tmp_path, rows)
    if malformed in {"quoting", "encoding"}:
        path.write_bytes(path.read_bytes() + (b'"oops' if malformed == "quoting" else b"\xff"))
    assert main(["run", str(project)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    error = json.loads(captured.err)
    assert error["error"] == "invalid_input"
    assert "weather csv" in error["message"].lower()
    if malformed == "width":
        assert "data record 2 contains 9 fields" in error["message"]


@pytest.mark.parametrize("name", ["g\x00hi", "load_\x00kwh", "load_kwh\x00_backup"])
def test_nul_header(tmp_path, rows, name):
    if name.endswith("_backup"):
        for i, row in enumerate(rows):
            row.insert(-1, name if i == 0 else "999")
    else:
        rows[0][COLUMNS.index(name.replace("\x00", ""))] = name
    write_csv(tmp_path, rows, bom=True)
    with pytest.raises(ValueError, match=r"weather CSV header: NUL byte \(0x00\)"):
        read(tmp_path)


@pytest.mark.parametrize("column,record", [
    ("start", 1), ("end", 3), ("ghi", 1), ("dni", 2), ("dhi", 3),
    ("temp_air", 1), ("wind_speed", 2), ("load_kwh", 3),
])
def test_nul_weather_field(tmp_path, rows, column, record):
    index = COLUMNS.index(column)
    value = rows[record][index]
    rows[record][index] = value[:1] + "\x00" + value[1:]
    path = write_csv(tmp_path, rows)
    assert b"\x00" in path.read_bytes()
    with pytest.raises(ValueError, match=rf"data record {record}: NUL byte"):
        read(tmp_path)


@pytest.mark.parametrize("note", ["Dhaka,\x00 BD", "first line\nsecond\x00 line"])
def test_nul_quoted_metadata(tmp_path, rows, note):
    for i, row in enumerate(rows):
        row.append("note" if i == 0 else "ঢাকা\nBD")
    rows[2][-1] = note
    write_csv(tmp_path, rows, bom=True, ending="\r\n")
    with pytest.raises(ValueError, match="data record 2: NUL byte"):
        read(tmp_path)


def test_nul_before_pandas_and_production(tmp_path, rows, project, monkeypatch):
    rows[1][2] = "7\x0040"
    write_csv(tmp_path, rows)
    parse = Mock(side_effect=AssertionError("pandas received NUL"))
    produce = Mock(side_effect=AssertionError("PV received NUL"))
    monkeypatch.setattr(sources.pd, "read_csv", parse)
    monkeypatch.setattr(api, "production", produce)
    with pytest.raises(ValueError, match="NUL byte"):
        api.simulate(project)
    parse.assert_not_called()
    produce.assert_not_called()


def test_checksum_precedes_nul(tmp_path, rows):
    rows[1][5] = "2\x009"
    write_csv(tmp_path, rows)
    with pytest.raises(ValueError, match="Weather SHA-256 mismatch"):
        sources.read_weather(tmp_path, {"file": "demo.csv", "sha256": "0" * 64})


def test_cli_nul(tmp_path, rows, project, capsys):
    rows[1][5] = "2\x009"
    write_csv(tmp_path, rows)
    assert main(["run", str(project)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    error = json.loads(captured.err)
    assert error["error"] == "invalid_input"
    assert "data record 1: NUL byte" in error["message"]
