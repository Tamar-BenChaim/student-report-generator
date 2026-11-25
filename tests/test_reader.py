from pathlib import Path

import pytest

from student_report_generator.reader import (
    SheetFormatError,
    cell_text,
    normalize_id,
    parse_rows,
    read_teacher_sheet,
)
from student_report_generator.sample_data import write_teacher_sheet


def test_reads_metadata_and_rows(tmp_path: Path):
    path = write_teacher_sheet(
        tmp_path / "f.xlsx", "ט1", "גב' מחנכת", "גב' מורה", "חומש",
        [("רחל לוי", "0234567"), ("שרה כהן", "345678")],
        {"0234567": ("95", "השתתפות", "מצוינת")},
    )
    sheet = read_teacher_sheet(path)
    assert sheet.teacher == "גב' מורה"
    assert sheet.subject == "חומש"
    assert sheet.homeroom == "גב' מחנכת"
    # example row from the template is skipped, leading zero is dropped
    assert list(sheet.rows) == ["234567", "345678"]
    assert sheet.rows["234567"].grades == "95"
    assert sheet.rows["234567"].is_filled
    assert not sheet.rows["345678"].is_filled


def test_value_in_next_cell_and_moved_columns():
    rows = [
        ["שם המורה:", "", "גב' לוי"],
        ["מקצוע", "נביא"],
        ["ציונים", "ת.ז.", "שם", "התרשמות כללית", "נקודת החוזק"],
        ["88", "111", "חנה", "טובה", "קריאה"],
    ]
    sheet = parse_rows(rows, Path("x.xlsx"))
    assert sheet.teacher == "גב' לוי"
    assert sheet.subject == "נביא"
    row = sheet.rows["111"]
    assert (row.name, row.grades, row.strength, row.impression) == ("חנה", "88", "קריאה", "טובה")


def test_duplicate_id_warns():
    rows = [["שם", "ת.ז."], ["א", "1"], ["ב", "1"]]
    sheet = parse_rows(rows, Path("x.xlsx"))
    assert len(sheet.rows) == 1
    assert sheet.warnings


def test_missing_id_header_raises():
    with pytest.raises(SheetFormatError):
        parse_rows([["שם", "ציונים"]], Path("x.xlsx"))


@pytest.mark.parametrize("raw,expected", [(None, ""), (95.0, "95"), (92.5, "92.5"), (" א ", "א")])
def test_cell_text(raw, expected):
    assert cell_text(raw) == expected


def test_normalize_id():
    assert normalize_id("012-345 678") == "12345678"


def test_rows_missing_id_or_name_are_reported():
    rows = [["שם", "ת.ז."], ["רחל", ""], ["", "555"], ["", ""], ["שרה", "1"]]
    sheet = parse_rows(rows, Path("x.xlsx"))
    assert list(sheet.rows) == ["1"]
    assert len(sheet.warnings) == 2
    assert "שורה 2" in sheet.warnings[0] and "שורה 3" in sheet.warnings[1]


def test_corrupt_file_has_hebrew_message(tmp_path: Path):
    bad = tmp_path / "bad.xlsx"
    bad.write_bytes(b"not an excel file")
    with pytest.raises(SheetFormatError, match="פגום"):
        read_teacher_sheet(bad)
