from docx import Document
from docx.oxml.ns import qn

from student_report_generator.docx_writer import write_reports
from student_report_generator.models import ReportSettings, StudentReport, SubjectEntry


def test_document_is_right_to_left(tmp_path):
    report = StudentReport("1", "רחל לוי", "ט1", "גב' מחנכת", [
        SubjectEntry("חומש", "גב' א", "95", "השתתפות", "מצוינת"),
        SubjectEntry("אנגלית", "גב' ב"),
    ])
    path = write_reports([report], tmp_path / "r.docx", ReportSettings("מוסד", "כותרת"))
    doc = Document(path)

    normal = doc.styles["Normal"].element
    assert normal.find(qn("w:pPr")).find(qn("w:bidi")) is not None
    for table in doc.tables:
        assert table._tbl.tblPr.find(qn("w:bidiVisual")) is not None

    report_table = doc.tables[1]
    assert [c.text for c in report_table.rows[0].cells][2] == "ציונים"
    assert [c.text for c in report_table.rows[2].cells] == ["אנגלית", "גב' ב", "", "", ""]


def test_report_without_entries_has_no_subject_table(tmp_path):
    report = StudentReport("1", "רחל לוי", "ט1", "גב' מחנכת", [])
    path = write_reports([report], tmp_path / "r.docx", ReportSettings("מוסד", "כותרת"))
    doc = Document(path)
    assert len(doc.tables) == 1  # only the name/class box
    assert any("לא התקבלו נתונים" in p.text for p in doc.paragraphs)
