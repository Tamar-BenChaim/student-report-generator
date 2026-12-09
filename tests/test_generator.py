from docx import Document
from openpyxl import load_workbook

from student_report_generator.collector import discover_classes
from student_report_generator.generator import OutputMode, generate, safe_filename
from student_report_generator.models import ReportSettings

SETTINGS = ReportSettings(institution="מוסד לדוגמה", title='דו"ח לאסיפת הורים')


def _all_text(path):
    doc = Document(path)
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.extend(cell.text for cell in row.cells)
    return "\n".join(parts)


def test_per_student(sample_root, tmp_path):
    out_parent = tmp_path / "out"
    out_parent.mkdir()
    summary = generate(discover_classes(sample_root), OutputMode.PER_STUDENT, out_parent, SETTINGS)

    assert summary.students == 36
    assert summary.documents == 36
    files = sorted((summary.output_dir / "ט1").glob("*.docx"))
    assert len(files) == 12
    text = _all_text(files[0])
    assert "מוסד לדוגמה" in text and "ציונים" in text and "חומש" in text
    assert (summary.output_dir / "סיכום.xlsx").exists()


def test_per_class_has_page_per_student(sample_root, tmp_path):
    classes = [c for c in discover_classes(sample_root) if c.name == "ט1"]
    summary = generate(classes, OutputMode.PER_CLASS, tmp_path, SETTINGS)
    doc_path = summary.output_dir / "ט1 - כל התלמידות.docx"
    doc = Document(doc_path)
    # info + subjects table per student, plus the homeroom table for 10 of the 12
    assert len(doc.tables) == 34
    breaks = [p for p in doc.paragraphs if p.paragraph_format.page_break_before]
    assert len(breaks) == 11

    summary_book = load_workbook(summary.output_dir / "סיכום.xlsx")
    assert summary_book.sheetnames == ["מצב מילוי", "אזהרות"]


def test_check_only_writes_nothing(sample_root, tmp_path):
    summary = generate(discover_classes(sample_root), OutputMode.CHECK_ONLY, None, SETTINGS)
    assert summary.output_dir is None and summary.documents == 0
    assert summary.issues
    assert list(tmp_path.iterdir()) == [sample_root]


def test_stop_and_progress(sample_root, tmp_path):
    calls = []
    summary = generate(
        discover_classes(sample_root), OutputMode.CHECK_ONLY, None, SETTINGS,
        on_progress=lambda d, t, n: calls.append((d, t, n)),
        should_stop=lambda: len(calls) >= 1,
    )
    assert summary.stopped and len(summary.classes) == 1


def test_safe_filename():
    assert safe_filename('ט1 - רחל "לוי"?') == "ט1 - רחל לוי"
    assert safe_filename("...") == "ללא שם"


def test_bad_logo_fails_before_creating_output(sample_root, tmp_path):
    import pytest

    from student_report_generator.docx_writer import LogoError

    out = tmp_path / "out"
    out.mkdir()
    settings = ReportSettings("מוסד", "כותרת", logo=tmp_path / "missing.png")
    with pytest.raises(LogoError):
        generate(discover_classes(sample_root), OutputMode.PER_CLASS, out, settings)
    assert list(out.iterdir()) == []
    # the completeness check does not need the logo
    generate(discover_classes(sample_root), OutputMode.CHECK_ONLY, None, settings)
