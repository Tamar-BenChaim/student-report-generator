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


def test_current_template_layout(tmp_path: Path):
    # Rows 5-8 of the current template: labels in column A, values typed in column B.
    rows = [
        ["מכיל מידע רגיש"], ["מוסד"], [""], [""],
        ["שם המורה:", "גב' לוי", ""],
        ["מקצוע:", "חומש"],
        ["כיתה: ט1 (המורה:חנה גב' קרשינסקי)"],
        ["", "שם", "ת.ז.", "ציונים", "נקודת החוזק", "התרשמות כללית + ביצוע מטלות"],
        ["1", "שרה כהן - דוגמא", "123456789"],
        ["2", "רחל לוי", "234567", "95", "", ""],
    ]
    sheet = parse_rows(rows, tmp_path / "x.xlsx")
    assert (sheet.teacher, sheet.subject, sheet.homeroom) == ("גב' לוי", "חומש", "גב' חנה קרשינסקי")
    assert list(sheet.rows) == ["234567"]


def test_previous_template_layout(tmp_path: Path):
    # The earlier template: values after the colon, subject below the class line.
    rows = [
        ["שם המורה: גב' לוי"],
        ["כיתה: ט1 (המורה:גב' כהן)"],
        ["מקצוע: נביא"],
        ["", "שם", "ת.ז.", "ציונים"],
        ["1", "רחל לוי", "234567", "90"],
    ]
    sheet = parse_rows(rows, tmp_path / "x.xlsx")
    assert (sheet.teacher, sheet.subject, sheet.homeroom) == ("גב' לוי", "נביא", "גב' כהן")


@pytest.mark.parametrize("raw,expected", [
    ("לוי", "גב' לוי"),
    ("רחל  לוי", "גב' רחל לוי"),
    ("גב' לוי", "גב' לוי"),
    ("גב׳ לוי", "גב' לוי"),
    ("גב ' לוי", "גב' לוי"),
    ("הגב' לוי", "גב' לוי"),
    ("גברת לוי", "גב' לוי"),
    # the school's system writes the homeroom teacher with the title in the middle
    ("חנה גב' קרשינסקי", "גב' חנה קרשינסקי"),
    ("חנה גב' רוזובסקי", "גב' חנה רוזובסקי"),
    ("רוזובסקי חנה גב'", "גב' רוזובסקי חנה"),
    ("הרבנית לוי", "הרבנית לוי"),
    ("רחל מרת לוי", "מרת רחל לוי"),
    ("גבריאלי", "גב' גבריאלי"),
    ("", ""),
])
def test_with_title(raw, expected):
    from student_report_generator.reader import with_title

    assert with_title(raw) == expected


def test_teacher_and_homeroom_get_title():
    rows = [
        ["שם המורה:", "לוי"],
        ["מקצוע:", "חומש"],
        ["כיתה: ט1 (המורה:כהן)"],
        ["", "שם", "ת.ז."],
    ]
    sheet = parse_rows(rows, Path("x.xlsx"))
    assert sheet.teacher == "גב' לוי"
    assert sheet.homeroom == "גב' כהן"


def _template_rows(row5: list[str], row6: list[str]) -> list[list[str]]:
    return [
        ["מכיל מידע רגיש"], ["מוסד"], [""], [""], row5, row6,
        ["כיתה: ט1 (המורה:כהן)"],
        ["", "שם", "ת.ז.", "ציונים", "נקודת החוזק", "התרשמות כללית + ביצוע מטלות"],
        ["2", "רחל לוי", "234567", "95", "", ""],
    ]


@pytest.mark.parametrize("row5,row6,teacher,subject", [
    # the teacher typed over the labels
    (["רחל לוי"], ["חומש"], "גב' רחל לוי", "חומש"),
    (["", "", "לוי"], ["", "נביא:"], "גב' לוי", "נביא"),
    # labels kept: the value next to them wins, as before
    (["שם המורה:", "לוי"], ["מקצוע:", "דינים"], "גב' לוי", "דינים"),
    # nothing filled in
    (["שם המורה:"], ["מקצוע:"], "", ""),
    ([""], [""], "", ""),
])
def test_teacher_and_subject_by_row_when_labels_are_missing(row5, row6, teacher, subject,
                                                           tmp_path):
    sheet = parse_rows(_template_rows(row5, row6), tmp_path / "x.xlsx")
    assert (sheet.teacher, sheet.subject) == (teacher, subject)


def test_row_fallback_ignores_other_labels(tmp_path):
    # the class label is on the teacher's row; it must not be taken as her name
    rows = _template_rows(["כיתה: ט1"], ["חומש"])
    assert parse_rows(rows, tmp_path / "x.xlsx").teacher == ""
