import pytest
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
    # the printed headers are worded for the students, not as in the Excel template
    assert [c.text for c in report_table.rows[0].cells] == [
        "מקצוע", "שם המורה", "ציונים", "התרשמות כללית", "התנהלות לימודית"]
    assert [c.text for c in report_table.rows[2].cells] == ["אנגלית", "גב' ב", "", "", ""]


def test_report_without_entries_has_no_subject_table(tmp_path):
    report = StudentReport("1", "רחל לוי", "ט1", "גב' מחנכת", [])
    path = write_reports([report], tmp_path / "r.docx", ReportSettings("מוסד", "כותרת"))
    doc = Document(path)
    assert len(doc.tables) == 1  # only the name/class box
    assert any("לא התקבלו נתונים" in p.text for p in doc.paragraphs)


def _make_png(path, width, height):
    """A minimal valid PNG, so the tests do not depend on Pillow."""
    import struct
    import zlib

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(
            ">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + b"\xff\xff\xff" * width for _ in range(height))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    path.write_bytes(png)
    return path


def _header_images(doc):
    """(width, height) in EMU of each picture in the first section's header."""
    extents = doc.sections[0].header._element.xpath(".//wp:inline/wp:extent")
    return [(int(e.get("cx")), int(e.get("cy"))) for e in extents]


def test_logo_in_header_top_left(tmp_path):
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm

    logo = _make_png(tmp_path / "logo.png", 200, 100)
    reports = [StudentReport(str(i), f"תלמידה {i}", "ט1", "", [SubjectEntry("חומש", "גב' א", "90")])
               for i in range(3)]
    path = write_reports(reports, tmp_path / "r.docx", ReportSettings("מוסד", "כותרת", logo=logo))
    doc = Document(path)

    header = doc.sections[0].header
    assert not header.is_linked_to_previous
    paragraph = header.paragraphs[0]
    assert paragraph.alignment == WD_ALIGN_PARAGRAPH.LEFT
    assert paragraph._p.pPr.find(qn("w:bidi")).get(qn("w:val")) == "0"
    images = _header_images(doc)
    assert len(images) == 1  # one header, repeated on every page
    width, height = images[0]
    assert abs(height - Cm(2.8)) <= 1 and width <= Cm(7.5) + 1  # "medium" is the default
    assert len(doc.inline_shapes) == 0  # nothing in the body itself


def test_wide_logo_is_limited_by_width(tmp_path):
    from docx.shared import Cm

    logo = _make_png(tmp_path / "wide.png", 1000, 50)
    report = StudentReport("1", "רחל", "ט1", "", [])
    path = write_reports([report], tmp_path / "r.docx", ReportSettings(logo=logo))
    width, height = _header_images(Document(path))[0]
    assert abs(width - Cm(7.5)) <= 1 and height < Cm(2.8)


def test_no_logo_leaves_header_empty(tmp_path):
    report = StudentReport("1", "רחל", "ט1", "", [])
    path = write_reports([report], tmp_path / "r.docx", ReportSettings())
    assert _header_images(Document(path)) == []


def test_bad_logo_is_rejected(tmp_path):
    import pytest

    from student_report_generator.docx_writer import LogoError, check_logo

    with pytest.raises(LogoError, match="לא נמצא"):
        check_logo(tmp_path / "missing.png")
    svg = tmp_path / "logo.svg"
    svg.write_text("<svg/>")
    with pytest.raises(LogoError, match="PNG"):
        check_logo(svg)
    fake = tmp_path / "fake.png"
    fake.write_bytes(b"not an image")
    with pytest.raises(LogoError, match="פגום"):
        check_logo(fake)


@pytest.mark.parametrize("size,box", [("small", (5.0, 1.8)), ("medium", (7.5, 2.8)),
                                      ("large", (10.0, 3.7))])
def test_logo_sizes(tmp_path, size, box):
    from docx.shared import Cm

    logo = _make_png(tmp_path / "logo.png", 2000, 745)  # proportions of a real school logo
    report = StudentReport("1", "רחל", "ט1", "", [])
    path = write_reports([report], tmp_path / "r.docx", ReportSettings(logo=logo, logo_size=size))
    width, height = _header_images(Document(path))[0]
    assert width <= Cm(box[0]) + 1 and height <= Cm(box[1]) + 1
    assert abs(width - Cm(box[0])) <= 1 or abs(height - Cm(box[1])) <= 1


def test_homeroom_table_above_subjects(tmp_path):
    report = StudentReport(
        "1", "רחל לוי", "ט1", "גב' קרליבך",
        [SubjectEntry("חומש", "גב' א", "95", "השתתפות", "מצוינת")],
        homeroom_entries=[SubjectEntry("מחשבה", "גב' קרליבך", "67", "התמדה", "חסרה עבודה")],
    )
    doc = Document(write_reports([report], tmp_path / "r.docx", ReportSettings()))
    assert len(doc.tables) == 3  # info, homeroom, subjects
    homeroom = doc.tables[1]
    assert homeroom.rows[0].cells[0].text == "מקצועות המחנכת, גב' קרליבך"
    assert [c.text for c in homeroom.rows[1].cells] == [
        "מקצוע", "ציונים", "התרשמות כללית", "התנהלות לימודית"]
    assert [c.text for c in homeroom.rows[2].cells] == ["מחשבה", "67", "התמדה", "חסרה עבודה"]
    assert doc.tables[2].rows[0].cells[0].text == "מקצוע"


def test_homeroom_table_only(tmp_path):
    report = StudentReport("1", "רחל", "ט1", "גב' כהן", [],
                           homeroom_entries=[SubjectEntry("נביא", "גב' כהן", impression="יפה")])
    doc = Document(write_reports([report], tmp_path / "r.docx", ReportSettings()))
    assert len(doc.tables) == 2
    assert doc.tables[1].rows[2].cells[3].text == "יפה"
    assert not any("לא התקבלו" in p.text for p in doc.paragraphs)
