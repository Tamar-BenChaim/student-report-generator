"""Write student reports as right-to-left Word documents."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.image.exceptions import UnrecognizedImageError
from docx.image.image import Image as DocxImage
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .models import LOGO_SIZES, ReportSettings, StudentReport

FONT = "Arial"
HEAD_FILL = "E3ECEA"
INFO_FILL = "EEF3F2"
LABEL_GRAY = RGBColor(0x55, 0x55, 0x55)

# (header, width) – total 17 cm = A4 width minus 2 cm margins on each side
COLUMNS = [
    ("מקצוע", 2.6),
    ("שם המורה", 2.8),
    ("ציונים", 2.0),
    ("נקודת החוזק", 4.4),
    ("התרשמות כללית + ביצוע מטלות", 5.2),
]

# The homeroom teacher's table: only the columns she actually filled are printed,
# and the free-text columns share whatever width the grades column leaves.
HOMEROOM_COLUMNS = [
    ("grades", "ציונים", 2.0),
    ("strength", "נקודת החוזק", 6.0),
    ("impression", "התרשמות כללית + ביצוע מטלות", 9.0),
]

# Word rejects files whose child elements are out of schema order, so every
# element we add by hand is inserted according to these lists.
_PPR_ORDER = [
    "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
    "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
    "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN",
    "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing",
    "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment",
    "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange",
]
_RPR_ORDER = [
    "rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "dstrike",
    "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid", "vanish",
    "webHidden", "color", "spacing", "w", "kern", "position", "sz", "szCs", "highlight",
    "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs", "em", "lang",
    "eastAsianLayout", "specVanish", "oMath",
]
_TBLPR_ORDER = [
    "tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
    "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd",
    "tblLayout", "tblCellMar", "tblLook",
]
_TCPR_ORDER = [
    "cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap",
    "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark",
]


def _set_child(parent, tag: str, order: list[str], **attrs: str):
    """Replace ``<w:tag>`` under ``parent`` and insert it in schema order."""
    for old in parent.findall(qn(f"w:{tag}")):
        parent.remove(old)
    element = OxmlElement(f"w:{tag}")
    for key, value in attrs.items():
        element.set(qn(f"w:{key}"), value)
    position = order.index(tag)
    later = {qn(f"w:{t}") for t in order[position + 1:]}
    for index, child in enumerate(parent):
        if child.tag in later:
            parent.insert(index, element)
            return element
    parent.append(element)
    return element


def _configure_document(doc) -> None:
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    for side in ("left_margin", "right_margin"):
        setattr(section, side, Cm(2))
    section.top_margin = section.bottom_margin = Cm(1.8)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(11)
    rpr = normal.element.get_or_add_rPr()
    _set_child(rpr, "rFonts", _RPR_ORDER, ascii=FONT, hAnsi=FONT, cs=FONT)
    _set_child(rpr, "sz", _RPR_ORDER, val="22")
    _set_child(rpr, "szCs", _RPR_ORDER, val="22")
    _set_child(rpr, "rtl", _RPR_ORDER)
    _set_child(rpr, "lang", _RPR_ORDER, val="he-IL", bidi="he-IL")
    ppr = normal.element.get_or_add_pPr()
    _set_child(ppr, "bidi", _PPR_ORDER)
    _set_child(ppr, "spacing", _PPR_ORDER, before="0", after="0")

    doc.core_properties.author = ""
    doc.core_properties.comments = ""


def _run(paragraph, text: str, size: float | None = None, bold: bool = False, color=None):
    run = paragraph.add_run(text)
    rpr = run._r.get_or_add_rPr()
    if bold:
        _set_child(rpr, "b", _RPR_ORDER)
        _set_child(rpr, "bCs", _RPR_ORDER)
    if color is not None:
        run.font.color.rgb = color
    if size:
        half_points = str(int(size * 2))
        _set_child(rpr, "sz", _RPR_ORDER, val=half_points)
        _set_child(rpr, "szCs", _RPR_ORDER, val=half_points)
    _set_child(rpr, "rtl", _RPR_ORDER)
    return run


def _paragraph(container, text: str = "", size=None, bold=False, color=None, align=None,
               space_after: float = 0):
    paragraph = container.add_paragraph()
    if text:
        _run(paragraph, text, size=size, bold=bold, color=color)
    if align is not None:
        paragraph.alignment = align
    if space_after:
        paragraph.paragraph_format.space_after = Pt(space_after)
    return paragraph


def _cell_paragraph(cell):
    """The cell's first (empty) paragraph – Word cells always contain one."""
    return cell.paragraphs[0]


def _pad(paragraph):
    """Breathing room above and below the text of a table cell."""
    paragraph.paragraph_format.space_before = Pt(3)
    paragraph.paragraph_format.space_after = Pt(3)
    return paragraph


def _shade(cell, fill: str) -> None:
    _set_child(cell._tc.get_or_add_tcPr(), "shd", _TCPR_ORDER, val="clear", color="auto", fill=fill)


def _rtl_table(table) -> None:
    _set_child(table._tbl.tblPr, "bidiVisual", _TBLPR_ORDER)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False


LOGO_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".bmp"}


class LogoError(Exception):
    """The chosen logo file cannot be placed in the report."""


def check_logo(path: Path) -> None:
    """Raise :class:`LogoError` with a Hebrew message if ``path`` is not a usable image."""
    if not path.is_file():
        raise LogoError(f"קובץ הלוגו לא נמצא: {path}")
    if path.suffix.lower() not in LOGO_SUFFIXES:
        raise LogoError("הלוגו צריך להיות תמונה מסוג PNG, JPG, GIF או BMP.")
    try:
        DocxImage.from_file(str(path))
    except (UnrecognizedImageError, OSError, ValueError) as exc:
        raise LogoError("לא ניתן לקרוא את קובץ הלוגו. ייתכן שהוא פגום.") from exc


def _logo_size(path: Path, size: str) -> dict:
    """Fit the logo in the box chosen for ``size``, keeping its proportions."""
    max_width, max_height = LOGO_SIZES.get(size, LOGO_SIZES["medium"])
    image = DocxImage.from_file(str(path))
    ratio = image.px_width / image.px_height if image.px_height else 1
    if ratio * max_height > max_width:
        return {"width": Cm(max_width)}
    return {"height": Cm(max_height)}


def _add_logo(doc, path: Path, size: str) -> None:
    """Put the logo in the page header, at the top left of every page."""
    check_logo(path)
    paragraph = doc.sections[0].header.paragraphs[0]
    ppr = paragraph._p.get_or_add_pPr()
    # A left-to-right paragraph, so "left" means the physical left edge of the page.
    _set_child(ppr, "bidi", _PPR_ORDER, val="0")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.add_run().add_picture(str(path), **_logo_size(path, size))


def _set_widths(table, widths_cm: list[float]) -> None:
    """Fix column widths so Word and LibreOffice both respect them."""
    twips = [round(w * 567) for w in widths_cm]
    tbl_pr = table._tbl.tblPr
    _set_child(tbl_pr, "tblW", _TBLPR_ORDER, w=str(sum(twips)), type="dxa")
    _set_child(tbl_pr, "tblLayout", _TBLPR_ORDER, type="fixed")
    for grid_col, width in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), twips, strict=True):
        grid_col.set(qn("w:w"), str(width))
    for row in table.rows:
        for cell, width in zip(row.cells, widths_cm, strict=True):
            cell.width = Cm(width)


def _bottom_border(paragraph) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    borders = _set_child(ppr, "pBdr", _PPR_ORDER)
    bottom = OxmlElement("w:bottom")
    for key, value in {"val": "single", "sz": "12", "space": "4", "color": "222222"}.items():
        bottom.set(qn(f"w:{key}"), value)
    borders.append(bottom)


def _add_card(doc, report: StudentReport, settings: ReportSettings, new_page: bool) -> None:
    first = _paragraph(doc, 'בס"ד', size=9)
    first.paragraph_format.page_break_before = new_page

    if settings.institution:
        _paragraph(doc, settings.institution, size=18, bold=True, space_after=2)
    title = _paragraph(doc, settings.title, size=13, space_after=10)
    _bottom_border(title)
    _paragraph(doc, space_after=4)

    info = doc.add_table(rows=1, cols=3)
    _rtl_table(info)
    for cell, (label, value) in zip(
        info.rows[0].cells,
        [("שם התלמידה", report.name), ("כיתה", report.class_name), ("מחנכת", report.homeroom)],
        strict=True,
    ):
        _shade(cell, INFO_FILL)
        _run(_cell_paragraph(cell), label, size=9, color=LABEL_GRAY)
        _run(cell.add_paragraph(), value, size=13, bold=True)
    _set_widths(info, [17 / 3] * 3)

    _paragraph(doc, space_after=6)

    if not report.has_data:
        _paragraph(doc, "לא התקבלו נתונים מהמורות.", size=11, color=LABEL_GRAY)
        return

    if report.homeroom_entry:
        _add_homeroom_table(doc, report.homeroom_entry)
        if report.entries:
            _paragraph(doc, space_after=6)
    if report.entries:
        _add_subjects_table(doc, report)


def _add_homeroom_table(doc, entry) -> None:
    """A separate table with what the homeroom teacher wrote, above the subjects."""
    columns = [c for c in HOMEROOM_COLUMNS if getattr(entry, c[0])]
    text_width = sum(w for key, _, w in columns if key != "grades")
    free = 17 - sum(w for key, _, w in columns if key == "grades")
    widths = [w if key == "grades" else w * free / text_width for key, _, w in columns]

    table = doc.add_table(rows=3, cols=len(columns))
    table.style = doc.styles["Table Grid"]
    _rtl_table(table)
    title = table.rows[0].cells[0]
    if len(columns) > 1:
        title = title.merge(table.rows[0].cells[-1])
    _shade(title, HEAD_FILL)
    _run(_pad(_cell_paragraph(title)), f"דבר המחנכת, {entry.teacher}", size=11, bold=True)
    for index, (key, header, _) in enumerate(columns):
        head, body = table.rows[1].cells[index], table.rows[2].cells[index]
        _shade(head, INFO_FILL)
        head_paragraph = _pad(_cell_paragraph(head))
        _run(head_paragraph, header, size=10, bold=True)
        body_paragraph = _pad(_cell_paragraph(body))
        _run(body_paragraph, getattr(entry, key), size=10.5)
        if key == "grades":
            head_paragraph.alignment = body_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_widths(table, widths)
    title.width = Cm(17)


def _add_subjects_table(doc, report: StudentReport) -> None:
    table = doc.add_table(rows=1, cols=len(COLUMNS))
    table.style = doc.styles["Table Grid"]
    _rtl_table(table)
    header = table.rows[0]
    header_trpr = header._tr.get_or_add_trPr()
    header_trpr.append(OxmlElement("w:tblHeader"))
    for index, (cell, (text, _)) in enumerate(zip(header.cells, COLUMNS, strict=True)):
        _shade(cell, HEAD_FILL)
        paragraph = _pad(_cell_paragraph(cell))
        _run(paragraph, text, size=10.5, bold=True)
        if index == 2:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for entry in report.entries:
        cells = table.add_row().cells
        values = [entry.subject, entry.teacher, entry.grades, entry.strength, entry.impression]
        for index, (cell, value) in enumerate(zip(cells, values, strict=True)):
            paragraph = _pad(_cell_paragraph(cell))
            if value:
                _run(paragraph, value, size=10.5, bold=index == 0)
            if index == 2:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_widths(table, [width for _, width in COLUMNS])


def build_document(reports: list[StudentReport], settings: ReportSettings):
    """Create an in-memory document with one page per student."""
    doc = Document()
    _configure_document(doc)
    # A new document starts with one empty paragraph; reuse the space.
    for paragraph in list(doc.paragraphs):
        paragraph._p.getparent().remove(paragraph._p)
    if settings.logo:
        _add_logo(doc, settings.logo, settings.logo_size)
    for index, report in enumerate(reports):
        _add_card(doc, report, settings, new_page=index > 0)
    doc.core_properties.title = settings.title
    return doc


def write_reports(reports: list[StudentReport], path: Path, settings: ReportSettings) -> Path:
    """Save ``reports`` (one page each) to ``path``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    build_document(reports, settings).save(path)
    return path
