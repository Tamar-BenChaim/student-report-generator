"""Read a single teacher's Excel sheet.

The expected layout (as produced by the school's management system) is:

* a few header rows with labels such as ``שם המורה:``, ``מקצוע:`` and
  ``כיתה: ט1 (המורה:...)`` – the value may follow the colon in the same cell
  or sit in the next non-empty cell of the row;
* a table header row that contains ``ת.ז.``;
* one row per student below it.

Columns are located by their header text, not by position, so teachers can
insert or move columns without breaking anything.
"""

from __future__ import annotations

import datetime as _dt
import io
import re
import zipfile
from pathlib import Path

import msoffcrypto
from msoffcrypto.exceptions import FileFormatError, InvalidKeyError
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from .models import StudentRow, TeacherSheet

SUPPORTED_SUFFIXES = {".xlsx", ".xlsm"}

_ID_HEADER = re.compile(r"^ת\s*[.\"'״׳]?\s*ז\s*\.?$")
_NAME_HEADERS = {"שם", "שם התלמידה", "שם מלא", "שם ומשפחה"}
_HOMEROOM = re.compile(r"כיתה.*\(\s*המורה\s*:\s*([^)]+)\)")
_EXAMPLE_ROW = re.compile(r"דוגמ[אה]")


class SheetFormatError(Exception):
    """The file was opened but does not look like a teacher's report sheet."""


class PasswordError(SheetFormatError):
    """The file is encrypted with a password to open, and no given password opens it."""


# Excel files with "a password to open" are encrypted inside an OLE container.
_OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def _decrypt(path: Path, passwords: list[str]) -> io.BytesIO:
    """Decrypt a password-protected workbook in memory; nothing is written to disk.

    A password that works is moved to the front of ``passwords``, so the next file
    (usually protected with the same password) is opened on the first try.
    """
    with path.open("rb") as handle:
        try:
            office = msoffcrypto.OfficeFile(handle)
            encrypted = office.is_encrypted()
        except (FileFormatError, OSError, ValueError) as exc:
            raise SheetFormatError("הקובץ פגום או שאינו קובץ Excel תקין") from exc
        if not encrypted:
            raise SheetFormatError("הקובץ פגום או שהוא בפורמט Excel ישן (xls)")
        if not passwords:
            raise PasswordError(
                'הקובץ מוגן בסיסמה. הזיני את הסיסמה ב"סיסמאות לקבצים מוגנים".')
        for index, password in enumerate(passwords):
            try:
                office.load_key(password=password)
                decrypted = io.BytesIO()
                office.decrypt(decrypted)
            except InvalidKeyError:
                continue
            except Exception as exc:  # an unusual encryption method, a damaged file ...
                raise SheetFormatError(f"לא ניתן לפתוח את הקובץ המוגן: {exc}") from exc
            passwords.insert(0, passwords.pop(index))
            decrypted.seek(0)
            return decrypted
    raise PasswordError("הקובץ מוגן בסיסמה, ואף אחת מהסיסמאות שהוזנו לא פותחת אותו.")


def cell_text(value: object) -> str:
    """Convert a raw cell value into the text a person would see."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "כן" if value else "לא"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, (_dt.datetime, _dt.date)):
        return value.strftime("%d/%m/%Y")
    return str(value).strip()


def normalize_id(raw: str) -> str:
    """Keep digits only and drop leading zeros (Excel often loses them anyway)."""
    return re.sub(r"\D", "", raw).lstrip("0")


_TITLE = re.compile(r"(?:^|\s)(?:ה?גב\s*['׳\"״]|גברת|מרת|הרבנית)(?=\s|$)")
_MRS = re.compile(r"(?:^|\s)(?:ה?גב\s*['׳\"״]|גברת)(?=\s|$)")
_OTHER_TITLE = re.compile(r"(?:^|\s)(מרת|הרבנית)(?=\s|$)")


def with_title(name: str) -> str:
    """Write a teacher's name as "גב' <first name> <last name>".

    The school's system writes the homeroom teacher as "חנה גב' קרשינסקי", so a title
    anywhere in the name is moved to the front. "גברת", "הגב'" and "גב׳" become "גב'";
    "מרת" and "הרבנית" are kept as they are, in front of the name.
    """
    name = " ".join(name.split())
    if not name:
        return name
    other = _OTHER_TITLE.search(name)
    title = other.group(1) if other else "גב'"
    bare = " ".join(_TITLE.sub(" ", name).split())
    return f"{title} {bare}" if bare else name


def same_teacher(a: str, b: str) -> bool:
    """Whether two spellings name the same teacher, ignoring titles and punctuation."""
    a, b = _TITLE.sub(" ", a), _TITLE.sub(" ", b)
    return bool(normalize_name(a)) and normalize_name(a) == normalize_name(b)


def normalize_name(name: str) -> str:
    """Name used only for comparing spellings between teachers."""
    return re.sub(r"[\s\-'\"״׳]", "", name)


def _is_id_header(text: str) -> bool:
    return bool(_ID_HEADER.match(text)) or text == "תעודת זהות"


def _meta_value(rows: list[list[str]], label: str) -> str:
    """Value that belongs to a label like ``מקצוע:`` in the rows above the table."""
    for row in rows:
        for j, cell in enumerate(row):
            if not cell.startswith(label):
                continue
            rest = cell[len(label):].lstrip(" :").strip()
            if rest:
                return rest
            return next((c for c in row[j + 1:] if c), "")
    return ""


# In the school's template the teacher is on row 5 and the subject on row 6, three and two
# rows above the table header (row 8). When the label is missing (for example the teacher
# typed her name over "שם המורה:"), the text on that row is used.
_TEACHER_ROW_ABOVE = 3
_SUBJECT_ROW_ABOVE = 2
_LABELS = ("שם המורה", "מקצוע", "כיתה")


def _row_value(rows: list[list[str]], index: int) -> str:
    """Text written on a fixed row, ignoring the labels of the template."""
    if not 0 <= index < len(rows):
        return ""
    texts = []
    for cell in rows[index]:
        if any(cell.startswith(label) for label in _LABELS):
            return ""  # another label is on this row: it is not the expected row
        if cell:
            texts.append(cell.strip(" :"))
    return " ".join(t for t in texts if t)


def read_rows(source: Path | io.BytesIO) -> list[list[str]]:
    """Return the first worksheet as a list of text rows."""
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        sheet = workbook.worksheets[0]
        return [[cell_text(v) for v in row] for row in sheet.iter_rows(values_only=True)]
    finally:
        workbook.close()


def parse_rows(rows: list[list[str]], path: Path) -> TeacherSheet:
    """Turn the text rows of a sheet into a :class:`TeacherSheet`."""
    header_idx = next(
        (i for i, row in enumerate(rows) if any(_is_id_header(c) for c in row)), None
    )
    if header_idx is None:
        raise SheetFormatError('לא נמצאה שורת כותרות עם "ת.ז."')

    columns: dict[str, int] = {}
    for j, text in enumerate(rows[header_idx]):
        if _is_id_header(text):
            columns["id"] = j
        elif text in _NAME_HEADERS:
            columns["name"] = j
        elif "ציונ" in text or "ציון" in text:
            columns["grades"] = j
        elif "חוזק" in text:
            columns["strength"] = j
        elif "התרשמות" in text:
            columns["impression"] = j
    if "name" not in columns:
        raise SheetFormatError('לא נמצאה עמודת "שם"')

    top = rows[:header_idx]
    homeroom = ""
    for row in top:
        for cell in row:
            match = _HOMEROOM.search(cell)
            if match:
                homeroom = with_title(match.group(1).strip())
                break
        if homeroom:
            break

    sheet = TeacherSheet(
        path=path,
        teacher=with_title(
            _meta_value(top, "שם המורה") or _row_value(top, header_idx - _TEACHER_ROW_ABOVE)),
        subject=_meta_value(top, "מקצוע") or _row_value(top, header_idx - _SUBJECT_ROW_ABOVE),
        homeroom=homeroom,
        rows={},
    )

    def get(row: list[str], key: str) -> str:
        j = columns.get(key)
        return row[j].strip() if j is not None and j < len(row) else ""

    for offset, row in enumerate(rows[header_idx + 1:]):
        excel_row = header_idx + 2 + offset
        student_id = normalize_id(get(row, "id"))
        name = get(row, "name")
        if _EXAMPLE_ROW.search(name) or (not student_id and not name):
            continue
        if not student_id:
            sheet.warnings.append(
                f'שורה {excel_row}: "{name}" בלי ת.ז. השורה לא נכללה בדוחות.')
            continue
        if not name:
            sheet.warnings.append(
                f"שורה {excel_row}: ת.ז. {student_id} בלי שם. השורה לא נכללה בדוחות.")
            continue
        if student_id in sheet.rows:
            sheet.warnings.append(f"ת.ז. {student_id} מופיעה פעמיים בקובץ. נלקחה השורה הראשונה.")
            continue
        sheet.rows[student_id] = StudentRow(
            student_id=student_id,
            name=name,
            grades=get(row, "grades"),
            strength=get(row, "strength"),
            impression=get(row, "impression"),
        )
    return sheet


def read_teacher_sheet(path: Path, passwords: list[str] | None = None) -> TeacherSheet:
    """Read one teacher's file from disk.

    ``passwords`` are tried on files that have a password to open (see :func:`_decrypt`).
    """
    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise SheetFormatError(f"סוג קובץ לא נתמך: {path.suffix}")
    source: Path | io.BytesIO = path
    with path.open("rb") as handle:
        if handle.read(len(_OLE_MAGIC)) == _OLE_MAGIC:
            source = _decrypt(path, passwords if passwords is not None else [])
    try:
        rows = read_rows(source)
    except (zipfile.BadZipFile, InvalidFileException, KeyError) as exc:
        raise SheetFormatError("הקובץ פגום או שאינו קובץ Excel תקין") from exc
    return parse_rows(rows, path)
