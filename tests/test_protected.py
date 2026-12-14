"""Excel files that have a password to open."""

from pathlib import Path

import pytest
from msoffcrypto.format.ooxml import OOXMLFile

from student_report_generator.collector import build_class, discover_classes
from student_report_generator.reader import PasswordError, SheetFormatError, read_teacher_sheet
from student_report_generator.sample_data import write_teacher_sheet


def _protected(path: Path, password: str, teacher="לוי", subject="חומש") -> Path:
    plain = path.with_name(path.stem + "-plain.tmp")
    write_teacher_sheet(plain, "ט1", "כהן", teacher, subject, [("רחל לוי", "111")],
                        {"111": ("90", "חזקה", "יפה")})
    with plain.open("rb") as source, path.open("wb") as target:
        OOXMLFile(source).encrypt(password, target)
    plain.unlink()
    return path


def test_protected_file_is_read_with_the_right_password(tmp_path):
    path = _protected(tmp_path / "f.xlsx", "סוד123")
    passwords = ["wrong", "סוד123"]
    sheet = read_teacher_sheet(path, passwords)
    assert sheet.rows["111"].grades == "90"
    assert passwords[0] == "סוד123"  # the working password is tried first next time
    assert sorted(p.name for p in tmp_path.iterdir()) == ["f.xlsx"]  # no decrypted copy


def test_protected_file_without_password(tmp_path):
    path = _protected(tmp_path / "f.xlsx", "1234")
    with pytest.raises(PasswordError, match="מוגן בסיסמה"):
        read_teacher_sheet(path)


def test_protected_file_with_wrong_passwords(tmp_path):
    path = _protected(tmp_path / "f.xlsx", "1234")
    with pytest.raises(PasswordError, match="אף אחת מהסיסמאות"):
        read_teacher_sheet(path, ["0000", "1111"])


def test_old_xls_renamed_to_xlsx_is_reported(tmp_path):
    path = tmp_path / "f.xlsx"
    path.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600)
    with pytest.raises(SheetFormatError):
        read_teacher_sheet(path, ["1234"])


def test_class_with_protected_and_plain_files(tmp_path):
    folder = tmp_path / "ט" / "ט1"
    folder.mkdir(parents=True)
    _protected(folder / "1.xlsx", "aaa", teacher="לוי", subject="חומש")
    _protected(folder / "2.xlsx", "bbb", teacher="שטרן", subject="נביא")
    write_teacher_sheet(folder / "3.xlsx", "ט1", "כהן", "כץ", "דינים", [("רחל לוי", "111")],
                        {"111": ("80", "", "")})
    classes = discover_classes(tmp_path)

    result = build_class(classes[0], ["aaa"])
    assert [e.subject for e in result.reports[0].entries] == ["חומש", "דינים"]
    assert any("2.xlsx" in i.message and "מוגן בסיסמה" in i.message for i in result.issues)

    result = build_class(classes[0], ["aaa", "bbb"])
    assert [e.subject for e in result.reports[0].entries] == ["חומש", "נביא", "דינים"]
    assert not result.issues


def test_parse_passwords():
    from student_report_generator.gui.passwords import parse_passwords

    assert parse_passwords("1234\n\n  \nab cd\n1234\n") == ["1234", "ab cd"]
