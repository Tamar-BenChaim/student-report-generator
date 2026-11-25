"""Generate a fictional folder tree for demos and tests.

All names and ID numbers here are invented. Never commit real student data.
"""

from __future__ import annotations

import random
from pathlib import Path

from openpyxl import Workbook

FIRST_NAMES = ["אסתר", "בתיה", "גיטל", "דבורה", "הדסה", "חיה", "יהודית", "לאה", "מלכה",
               "מרים", "נחמה", "פנינה", "צביה", "רבקה", "רחל", "שרה", "שושנה", "תמר"]
LAST_NAMES = ["אברהמי", "ברגמן", "גולדברג", "דויטש", "הורוביץ", "וולף", "זילבר", "טננבוים",
              "יעקובי", "כץ", "לנדאו", "מילר", "נוימן", "סגל", "פרל", "קפלן", "רוט", "שפירא"]
SUBJECTS = [("01 חומש", "חומש"), ("02 נביא", "נביא"), ("03 דינים", "דינים"),
            ("04 היסטוריה", "היסטוריה"), ("05 לשון", "לשון"), ("06 מתמטיקה", "מתמטיקה"),
            ("07 אנגלית", "אנגלית")]
TEACHERS = ["גב' אלון", "גב' בירנבוים", "גב' גרינפלד", "גב' דנציגר", "גב' הלפרין",
            "גב' וקסלר", "גב' זלצמן", "גב' חפץ"]
STRENGTHS = ["השתתפות פעילה", "הבנה מעמיקה", "כתיבה מסודרת", "זוכרת היטב את החומר",
             "חשיבה לוגית", "התמדה", "הבעה בעל פה"]
IMPRESSIONS = ["מגישה את כל המטלות בזמן", "תלמידה רצינית ומשקיעה", "מומלץ לחזור על החומר בבית",
               "חסרה עבודה אחת להגשה", "מתקדמת יפה", "כדאי להקפיד על סיכומים"]


def write_teacher_sheet(
    path: Path,
    class_name: str,
    homeroom: str,
    teacher: str,
    subject: str,
    students: list[tuple[str, str]],
    values: dict[str, tuple[str, str, str]] | None = None,
) -> Path:
    """Write one file in the same layout as the school's template.

    ``students`` is a list of ``(name, id)``. ``values`` maps an ID to
    ``(grades, strength, impression)``; missing IDs are left blank.
    """
    values = values or {}
    workbook = Workbook()
    sheet = workbook.active
    sheet.sheet_view.rightToLeft = True
    sheet["A1"] = "מכיל מידע רגיש לפי חוק הגנת הפרטיות - המוסר שלא כדין עובר עבירה"
    sheet["A2"] = "מוסד לדוגמה"
    sheet["C2"] = "דוחו\"ת לאסיפת הורים מחצית א'"
    sheet["A6"] = f"שם המורה: {teacher}" if teacher else "שם המורה:"
    sheet["A7"] = f"כיתה: {class_name} (המורה:{homeroom})"
    sheet["A8"] = f"מקצוע: {subject}" if subject else "מקצוע:"
    sheet["B9"], sheet["C9"] = "שם", "ת.ז."
    sheet["D9"], sheet["E9"], sheet["F9"] = "ציונים", "נקודת החוזק", "התרשמות כללית + ביצוע מטלות"
    sheet["B10"], sheet["C10"] = "ישראלה ישראלי- דוגמא", 123456789
    sheet["A10"] = 1
    for offset, (name, student_id) in enumerate(students):
        row = 11 + offset
        grades, strength, impression = values.get(student_id, ("", "", ""))
        sheet.cell(row, 1, offset + 2)
        sheet.cell(row, 2, name)
        sheet.cell(row, 3, int(student_id))
        sheet.cell(row, 4, grades or None)
        sheet.cell(row, 5, strength or None)
        sheet.cell(row, 6, impression or None)
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path


def make_sample_tree(root: Path, seed: int = 7) -> Path:
    """Create ``root/<layer>/<class>/*.xlsx`` with a few deliberate problems.

    * ט1 / אנגלית is left completely empty;
    * ט1 / היסטוריה is missing three students;
    * in ט2 one teacher spells a student's name differently.
    """
    rng = random.Random(seed)
    layout = {"ט": ["ט1", "ט2"], "י": ["י1"]}
    next_id = 200000001
    for layer, classes in layout.items():
        for class_name in classes:
            homeroom = rng.choice(TEACHERS)
            students = []
            for _ in range(12):
                name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
                students.append((name, str(next_id)))
                next_id += 7
            for (file_stem, subject), teacher in zip(
                SUBJECTS, rng.sample(TEACHERS, len(SUBJECTS)), strict=True
            ):
                listed = list(students)
                if class_name == "ט2" and subject == "לשון":
                    first_name, first_id = listed[0]
                    listed[0] = (first_name.replace(" ", "  ") + "י", first_id)
                values = {
                    sid: (str(rng.randint(70, 100)), rng.choice(STRENGTHS), rng.choice(IMPRESSIONS))
                    for _, sid in listed
                }
                if class_name == "ט1" and subject == "אנגלית":
                    values = {}
                if class_name == "ט1" and subject == "היסטוריה":
                    for _, sid in listed[-3:]:
                        values.pop(sid)
                write_teacher_sheet(
                    root / layer / class_name / f"{file_stem}.xlsx",
                    class_name, homeroom, teacher, subject, listed, values,
                )
    return root
