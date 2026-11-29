"""Build a large, fictional dataset full of edge cases.

Usage:  python scripts/make_stress_data.py <target-folder>

Creates four grade levels, 14 classes and about 435 students, with empty and
partly filled sheets, moved columns, bad ID numbers, name mismatches, corrupt
and unsupported files, empty folders and more. A file named "מה יש כאן.txt"
in the target folder lists every case that was planted. All names and ID
numbers are invented.
"""

import random
import sys
from pathlib import Path

from openpyxl import Workbook

rng = random.Random(2026)
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "stress_data")

FIRST = ["אסתר", "בתיה", "גיטל", "דבורה", "הדסה", "חיה", "יהודית", "לאה", "מלכה", "מרים",
         "נחמה", "פנינה", "צביה", "רבקה", "רחל", "שרה", "שושנה", "תמר", "אילה", "ברכה",
         "חנה", "יעל", "מיכל", "נעמי", "אביגיל", "בת שבע", "דינה", "הינדי", "פייגי", "רייזי"]
LAST = ["אברהמי", "ברגמן", "גולדברג", "דויטש", "הורוביץ", "וולף", "זילבר", "טננבוים", "יעקובי",
        "כץ", "לנדאו", "מילר", "נוימן", "סגל", "פרל", "קפלן", "רוט", "שפירא", "אלטמן", "בלום",
        "גרוס", "דרוק", "הלר", "ויס", "זוסמן", "חזן", "טייכמן", "לוינסון", "מנדלבוים", "רוזנברג"]
TEACHERS = [f"גב' {n}" for n in ["אלון", "בירנבוים", "גרינפלד", "דנציגר", "הלפרין", "וקסלר",
                                  "זלצמן", "חפץ", "טל", "יוסף", "כהנא", "לבנון", "מאיר", "נחום",
                                  "סופר", "עמר", "פריד", "צוקר", "קרליבך", "רובין", "שטרן", "תבור"]]
SUBJECTS = ["חומש", "נביא", "דינים", "מחשבה", "היסטוריה", "לשון", "מתמטיקה", "אנגלית",
            "מדעים", "חינוך"]
STRENGTHS = ["השתתפות פעילה", "הבנה מעמיקה", "כתיבה מסודרת", "זוכרת היטב את החומר",
             "חשיבה לוגית", "התמדה", "הבעה בעל פה", "יצירתיות", "עזרה לחברות", "סדר וארגון"]
IMPRESSIONS = ["מגישה את כל המטלות בזמן", "תלמידה רצינית ומשקיעה", "מומלץ לחזור על החומר בבית",
               "חסרה עבודה אחת להגשה", "מתקדמת יפה", "כדאי להקפיד על סיכומים",
               "חסרות שתי עבודות", "שיפור ניכר מתחילת השנה", "מקפידה על דיוק"]
LONG_TEXT = ("תלמידה מצוינת שמשקיעה רבות בלימודים, משתתפת באופן פעיל בשיעורים, מגישה את כל "
             "המטלות בזמן ובהשקעה ניכרת, עוזרת לחברותיה בכיתה ומהווה דוגמה אישית. מומלץ להמשיך "
             "באותה דרך ולהעמיק בקריאה עצמית של מקורות נוספים, וכן לשים לב לניסוח בעבודות "
             "הכתובות. ") * 2
HEADERS = ["", "שם", "ת.ז.", "ציונים", "נקודת החוזק", "התרשמות כללית + ביצוע מטלות"]

next_id = 300000000
used_names: set[str] = set()


def new_student():
    global next_id
    next_id += rng.randint(3, 97)
    while True:
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        if name not in used_names:
            used_names.add(name)
            return [name, str(next_id)]


def random_values(full=True):
    grade = rng.choice([str(rng.randint(55, 100))] * 6 + [
        f"{rng.randint(70, 100)}, {rng.randint(70, 100)}", "92.5", "לא נבחנה", "עובר", "100"])
    vals = [grade, rng.choice(STRENGTHS), rng.choice(IMPRESSIONS)]
    if not full:  # randomly blank out some cells
        vals = [v if rng.random() > 0.35 else "" for v in vals]
    return vals


def write_sheet(path, class_name, homeroom, teacher, subject, rows, *, header_row=8,
                headers=None, extra_top_rows=0, second_sheet=False, keep_example=True,
                meta_in_same_cell=False):
    wb = Workbook()
    ws = wb.active
    ws.sheet_view.rightToLeft = True
    ws["A1"] = "מכיל מידע רגיש לפי חוק הגנת הפרטיות - המוסר שלא כדין עובר עבירה"
    ws["A2"] = "מוסד לדוגמה"
    ws["C2"] = "דוחו\"ת לאסיפת הורים מחצית א' תשפ\"ז"
    ws["E2"] = "מערכת לדוגמה"
    base = 5 + extra_top_rows
    if meta_in_same_cell:  # older style: "שם המורה: ..." written inside the label cell
        ws.cell(base, 1, f"שם המורה: {teacher}" if teacher else "שם המורה:")
        ws.cell(base + 1, 1, f"מקצוע: {subject}" if subject else "מקצוע:")
    else:  # current template: label in column A, value in column B
        ws.cell(base, 1, "שם המורה:")
        ws.cell(base, 2, teacher or None)
        ws.cell(base + 1, 1, "מקצוע:")
        ws.cell(base + 1, 2, subject or None)
    ws.cell(base + 2, 1, f"כיתה: {class_name} (המורה:{homeroom})")
    h = header_row + extra_top_rows
    headers = headers or HEADERS
    for j, text in enumerate(headers, start=1):
        ws.cell(h, j, text or None)
    r = h + 1
    if keep_example:
        ws.cell(r, 1, 1)
        ws.cell(r, headers.index("שם") + 1, "ישראלה ישראלי- דוגמא")
        ws.cell(r, headers.index("ת.ז.") + 1, 123456789)
        r += 1
    for i, row in enumerate(rows):
        if row is None:  # an empty line in the middle of the table
            r += 1
            continue
        record = dict(zip(["שם", "ת.ז.", "ציונים", "נקודת החוזק",
                           "התרשמות כללית + ביצוע מטלות"], row, strict=False))
        ws.cell(r, 1, i + 2)
        for key, value in record.items():
            if key in headers and value not in ("", None):
                if key == "ת.ז." and str(value).isdigit() and not str(value).startswith("0"):
                    value = int(value)
                elif key == "ציונים" and value.isdigit():
                    value = int(value)
                ws.cell(r, headers.index(key) + 1, value)
        r += 1
    if second_sheet:
        other = wb.create_sheet("גיליון נוסף")
        other["A1"] = "גיליון שני – התוכנה אמורה לקרוא רק את הראשון"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


LAYERS = {"ט": 4, "י": 4, "יא": 3, "יב": 3}
notes = []

for layer, n_classes in LAYERS.items():
    for c in range(1, n_classes + 1):
        cls = f"{layer}{c}"
        folder = OUT / layer / cls
        homeroom = rng.choice(TEACHERS)
        students = [new_student() for _ in range(rng.randint(26, 36))]
        subjects = rng.sample(SUBJECTS, rng.randint(7, 10))
        for k, subject in enumerate(subjects, start=1):
            teacher = rng.choice(TEACHERS)
            rows = [[name, sid] + random_values() for name, sid in students]
            kw = {}
            fname = f"{k:02d} {subject}.xlsx"
            tag = (cls, subject)

            # --- edge cases, spread over different classes -------------------------
            if tag == ("ט1", subjects[1]):
                rows = [[name, sid, "", "", ""] for name, sid in students]
                notes.append(f"{cls}/{fname}: קובץ שלא מולא בכלל (כל התאים ריקים)")
            if tag == ("ט1", subjects[2]):
                rows = [[name, sid] + random_values(full=False) for name, sid in students]
                notes.append(f"{cls}/{fname}: מילוי חלקי – תאים ריקים אקראיים")
            if tag == ("ט1", subjects[3]):
                rows = rows[:-5]
                notes.append(f"{cls}/{fname}: חסרות 5 תלמידות ברשימה של המורה")
            if tag == ("ט2", subjects[0]):
                teacher = ""
                notes.append(f"{cls}/{fname}: שם המורה לא מולא")
            if tag == ("ט2", subjects[1]):
                subject_written = ""
                write_sheet(folder / fname, cls, homeroom, teacher, subject_written, rows)
                notes.append(f"{cls}/{fname}: מקצוע לא מולא – יילקח שם הקובץ")
                continue
            if tag == ("ט2", subjects[2]):
                rows[0][0] = rows[0][0].replace(" ", "  ") + "י"
                rows[3][0] = rows[3][0].split()[0]
                notes.append(f"{cls}/{fname}: שתי תלמידות כתובות בשם שונה (אותה ת.ז.)")
            if tag == ("ט2", subjects[3]):
                rows.insert(4, list(rows[2]))
                notes.append(f"{cls}/{fname}: ת.ז. כפולה באותו קובץ")
            if tag == ("ט3", subjects[0]):
                kw["headers"] = ["", "ת.ז.", "שם", "התרשמות כללית + ביצוע מטלות", "ציונים",
                                 "נקודת החוזק", "הערות נוספות"]
                notes.append(f"{cls}/{fname}: עמודות בסדר אחר + עמודה נוספת")
            if tag == ("ט3", subjects[1]):
                kw["extra_top_rows"] = 4
                notes.append(f"{cls}/{fname}: שורת הכותרות נמוכה יותר מהרגיל")
            if tag == ("ט3", subjects[2]):
                kw["meta_in_same_cell"] = True
                notes.append(f"{cls}/{fname}: מורה ומקצוע באותו תא אחרי הנקודתיים")
            if tag == ("ט3", subjects[3]):
                kw["second_sheet"] = True
                kw["keep_example"] = False
                notes.append(f"{cls}/{fname}: שני גיליונות בקובץ, ושורת הדוגמה נמחקה")
            if tag == ("ט4", subjects[0]):
                rows.insert(6, None)
                rows.insert(12, None)
                rows.insert(13, None)
                notes.append(f"{cls}/{fname}: שורות ריקות באמצע הטבלה")
            if tag == ("ט4", subjects[1]):
                rows[0][4] = LONG_TEXT
                rows[1][3] = LONG_TEXT[:200]
                notes.append(f"{cls}/{fname}: טקסט ארוך מאוד בהתרשמות ובנקודת החוזק")
            if tag == ("ט4", subjects[2]):
                rows[2][1] = "0" + rows[2][1][1:]
                rows[5][1] = rows[5][1][:3] + "-" + rows[5][1][3:]
                rows[7][1] = rows[7][1][:4] + " " + rows[7][1][4:]
                notes.append(f"{cls}/{fname}: ת.ז. עם מקף ורווח (צריכות להיקרא כרגיל), "
                             "ות.ז. אחת שבה ספרה הוחלפה ב־0 (התוכנה אמורה להתריע)")
            if tag == ("ט4", subjects[3]):
                rows.append(["תלמידה חדשה שהצטרפה", "399999991"] + random_values())
                notes.append(f"{cls}/{fname}: תלמידה שמופיעה רק אצל מורה אחת")
            if tag == ("י1", subjects[0]):
                rows[1][1] = ""
                rows[2][0] = ""
                notes.append(f"{cls}/{fname}: שורה עם שם בלי ת.ז., ושורה עם ת.ז. בלי שם")
            if tag == ("י1", subjects[1]):
                students[0][0] = 'שרה "שרי" כהן/לוי'
                rows[0][0] = students[0][0]
                notes.append(f"{cls}/{fname}: שם עם מרכאות ולוכסן (תווים אסורים בשם קובץ)")
            if tag == ("י2", subjects[0]):
                twin = list(rows[0])
                twin[1] = str(int(twin[1]) + 1)
                rows.append(twin)
                students.append([twin[0], twin[1]])
                notes.append(f"{cls}: שתי תלמידות עם אותו שם בדיוק וב־ת.ז. שונה")
            if tag == ("י3", subjects[0]):
                write_sheet(folder / fname, cls, homeroom, teacher, subject, [],
                            headers=["", "שם", "תעודה", "ציונים"], keep_example=False)
                notes.append(f"{cls}/{fname}: אין עמודת ת.ז. – הקובץ לא יקרא")
                continue

            write_sheet(folder / fname, cls, homeroom, teacher, subject, rows, **kw)

        # --- stray / unsupported files ---------------------------------------
        if cls == "י3":
            (folder / "99 קובץ פגום.xlsx").write_bytes(b"this is not really an excel file")
            notes.append(f"{cls}/99 קובץ פגום.xlsx: קובץ פגום")
            (folder / "98 פורמט ישן.xls").write_bytes(b"old")
            notes.append(f"{cls}/98 פורמט ישן.xls: Excel בפורמט ישן")
            (folder / "97 גוגל שיטס.gsheet").write_text('{"url": "https://example.invalid"}')
            notes.append(f"{cls}/97 גוגל שיטס.gsheet: קיצור דרך של Google Sheets")
            (folder / "~$01 חומש.xlsx").write_bytes(b"lock")
            notes.append(f"{cls}/~$...: קובץ נעילה של Excel – צריך להתעלם בשקט")
            (folder / "הערות למזכירה.txt").write_text("קובץ שאינו אקסל – צריך להתעלם", "utf-8")
            (folder / "ארכיון").mkdir()
            write_sheet(folder / "ארכיון" / "ישן.xlsx", cls, homeroom, "גב' ישנה", "ישן", [])
            notes.append(f"{cls}/ארכיון: תת־תיקייה בתוך כיתה – צריך להתעלם")

# empty class folder and empty grade level
(OUT / "יב" / "יב4").mkdir(parents=True)
notes.append("יב/יב4: תיקיית כיתה ריקה")
(OUT / "שכבה ריקה").mkdir()
notes.append("שכבה ריקה: שכבה בלי כיתות")
(OUT / "קובץ בתיקייה הראשית.txt").write_text("צריך להתעלם", "utf-8")

readme = OUT / "מה יש כאן.txt"
readme.write_text(
    "נתוני דמה לבדיקת התוכנה. כל השמות ומספרי ת.ז. בדויים.\n\n"
    "מקרי קצה שהוכנסו בכוונה:\n" + "\n".join(f"- {n}" for n in notes) + "\n",
    encoding="utf-8",
)
print(len(notes), "edge cases")
