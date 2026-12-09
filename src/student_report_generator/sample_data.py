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

HOMEROOM_STRENGTHS = ["אחראית ומסורה", "חברה טובה ורגישה", "בעלת מידות טובות",
                      "יוזמת ופעילה בכיתה", "שקדנית ומתמידה"]
HOMEROOM_NOTES = [
    "משתלבת יפה בחברה ומשמשת דוגמה לחברותיה.",
    "השנה ניכרת התקדמות יפה בהתמדה ובסדר.",
    "לוקחת חלק פעיל בפעילויות הכיתה ובחסד.",
    "כדאי לעודד אותה להשתתף יותר בשיעורים.",
]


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
    # Layout of the current template: labels in column A, values in column B,
    # table header on row 8, the template's example student on row 9.
    sheet["A5"], sheet["B5"] = "שם המורה:", teacher or None
    sheet["A6"], sheet["B6"] = "מקצוע:", subject or None
    sheet["A7"] = f"כיתה: {class_name} (המורה:{homeroom})"
    sheet["B8"], sheet["C8"] = "שם", "ת.ז."
    sheet["D8"], sheet["E8"], sheet["F8"] = "ציונים", "נקודת החוזק", "התרשמות כללית + ביצוע מטלות"
    sheet["A9"], sheet["B9"], sheet["C9"] = 1, "ישראלה ישראלי - דוגמא", 123456789
    for offset, (name, student_id) in enumerate(students):
        row = 10 + offset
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
    * in ט2 one teacher spells a student's name differently;
    * the homeroom teachers of ט1 and י1 also wrote a report on their class
      (subject "חינוך"), skipping a few students.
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
            if class_name in ("ט1", "י1"):
                own = random.Random(f"{seed}-{class_name}")  # keeps the other data unchanged
                notes = {
                    sid: ("", own.choice(HOMEROOM_STRENGTHS), own.choice(HOMEROOM_NOTES))
                    for _, sid in students[:-2]
                }
                write_teacher_sheet(
                    root / layer / class_name / "מחנכת.xlsx",
                    class_name, homeroom, homeroom, "חינוך", students, notes,
                )
    return root
