"""Walk the folder tree and assemble one report per student.

Expected tree::

    <root>/
        ט/            <- grade level ("layer")
            ט1/       <- class
                <one Excel file per teacher>
            ט2/
        י/
        ...
"""

from __future__ import annotations

import re
from pathlib import Path

from .models import (
    ClassFolder,
    ClassResult,
    FileStatus,
    Issue,
    StudentReport,
    SubjectEntry,
    TeacherSheet,
)
from .reader import (
    SUPPORTED_SUFFIXES,
    SheetFormatError,
    normalize_name,
    read_teacher_sheet,
    same_teacher,
)

_IGNORED_PREFIXES = ("~$", ".")
_GOOGLE_SHORTCUTS = {".gsheet"}
_OLD_EXCEL = {".xls"}


def natural_key(text: str) -> list:
    """Sort key that puts ``ט2`` before ``ט10``."""
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", text)]


def _subfolders(path: Path) -> list[Path]:
    return sorted(
        (p for p in path.iterdir() if p.is_dir() and not p.name.startswith(_IGNORED_PREFIXES)),
        key=lambda p: natural_key(p.name),
    )


def discover_classes(root: Path) -> list[ClassFolder]:
    """List every class folder under ``root`` (two levels deep)."""
    if not root.is_dir():
        raise FileNotFoundError(f"התיקייה לא נמצאה: {root}")
    return [
        ClassFolder(layer=layer.name, name=cls.name, path=cls)
        for layer in _subfolders(root)
        for cls in _subfolders(layer)
    ]


def _teacher_files(folder: Path) -> tuple[list[Path], list[str]]:
    files: list[Path] = []
    problems: list[str] = []
    for path in sorted(folder.iterdir(), key=lambda p: natural_key(p.name)):
        if not path.is_file() or path.name.startswith(_IGNORED_PREFIXES):
            continue
        suffix = path.suffix.lower()
        if suffix in SUPPORTED_SUFFIXES:
            files.append(path)
        elif suffix in _GOOGLE_SHORTCUTS:
            problems.append(
                f'"{path.stem}" הוא קובץ Google Sheets. יש להוריד אותו כקובץ Excel (‎.xlsx).'
            )
        elif suffix in _OLD_EXCEL:
            problems.append(f'"{path.name}" שמור בפורמט Excel ישן. יש לשמור אותו מחדש כ־‎.xlsx.')
    return files, problems


def _short_list(items: list[str], limit: int = 3) -> str:
    if len(items) <= limit:
        return ", ".join(items)
    return f"{', '.join(items[:limit])} ועוד {len(items) - limit}"


def build_class(folder: ClassFolder, passwords: list[str] | None = None) -> ClassResult:
    """Read every teacher file in a class folder and build the students' reports.

    The order of subjects in the report follows the order of the files
    in the folder (natural sort by file name).
    """
    issues: list[Issue] = []

    def warn(message: str) -> None:
        issues.append(Issue(folder.name, message))

    files, problems = _teacher_files(folder.path)
    for problem in problems:
        warn(problem)
    if not files:
        warn("אין בתיקייה קובצי Excel.")
        return ClassResult(folder, [], [], issues)

    sheets: list[TeacherSheet] = []
    for path in files:
        try:
            sheet = read_teacher_sheet(path, passwords)
        except SheetFormatError as exc:
            warn(f'לא ניתן לקרוא את "{path.name}": {exc}')
            continue
        except Exception as exc:  # corrupt file, locked file, ...
            warn(f'שגיאה בפתיחת "{path.name}": {exc}')
            continue
        if not sheet.subject:
            sheet.subject = path.stem
            warn(f'בקובץ "{path.name}" לא מולא מקצוע. נלקח שם הקובץ.')
        if not sheet.teacher:
            warn(f'בקובץ "{path.name}" ({sheet.subject}) לא מולא שם המורה. '
                 "בדוחות העמודה תישאר ריקה.")
        for message in sheet.warnings:
            warn(f"{sheet.subject}: {message}")
        sheets.append(sheet)

    # The class roster is every ID that appears in at least one teacher's file.
    # The first spelling of a name wins; other spellings are reported once per student.
    roster: dict[str, str] = {}
    spellings: dict[str, dict[str, list[str]]] = {}
    appearances: dict[str, int] = {}
    homeroom = ""
    for sheet in sheets:
        homeroom = homeroom or sheet.homeroom
        who = sheet.teacher or sheet.path.name
        for student_id, row in sheet.rows.items():
            roster.setdefault(student_id, row.name)
            appearances[student_id] = appearances.get(student_id, 0) + 1
            by_name = spellings.setdefault(student_id, {})
            key = normalize_name(row.name)
            if key not in by_name:
                by_name[key] = [row.name]
            by_name[key].append(who)

    for student_id, by_name in spellings.items():
        if len(by_name) > 1:
            variants = "; ".join(
                f'"{names[0]}" ({_short_list(list(dict.fromkeys(names[1:])))})'
                for names in by_name.values()
            )
            warn(f"ת.ז. {student_id} כתובה בשמות שונים: {variants}.")

    # An ID found in only a few files is often a typo in the ID number.
    if len(sheets) >= 3:
        for student_id, count in appearances.items():
            if count <= len(sheets) // 2:
                warn(
                    f'ת.ז. {student_id} ("{roster[student_id]}") מופיעה רק אצל {count} '
                    f"מתוך {len(sheets)} מורות. כדאי לבדוק שהת.ז. נכונה."
                )

    ordered_ids = sorted(roster, key=lambda sid: natural_key(roster[sid]))
    total = len(ordered_ids)

    statuses: list[FileStatus] = []
    for sheet in sheets:
        filled = sum(1 for row in sheet.rows.values() if row.is_filled)
        status = FileStatus(
            layer=folder.layer,
            class_name=folder.name,
            subject=sheet.subject,
            teacher=sheet.teacher,
            filled=filled,
            total=total,
            path=sheet.path,
        )
        if filled == 0:
            warn(f"{sheet.subject}: הקובץ לא מולא.")
        statuses.append(status)

    def entry(sheet: TeacherSheet, student_id: str) -> SubjectEntry | None:
        row = sheet.rows.get(student_id)
        if row is None or not row.is_filled:
            return None
        return SubjectEntry(
            subject=sheet.subject,
            teacher=sheet.teacher,
            grades=row.grades,
            strength=row.strength,
            impression=row.impression,
        )

    # The homeroom teacher (named in "כיתה: ט1 (המורה:...)") gets her own table.
    homerooms = list(dict.fromkeys(sheet.homeroom for sheet in sheets if sheet.homeroom))
    if len(homerooms) > 1:
        warn(f"בקבצים כתובות מחנכות שונות לכיתה: {', '.join(homerooms)}. "
             f"בדוחות הודפסה {homeroom}.")
    is_homeroom = {
        id(sheet): bool(homeroom) and same_teacher(sheet.teacher, homeroom) for sheet in sheets
    }

    # A teacher appears in a student's report only if she wrote something about her.
    reports: list[StudentReport] = []
    for student_id in ordered_ids:
        entries, homeroom_entries = [], []
        for sheet in sheets:
            found = entry(sheet, student_id)
            if found:
                (homeroom_entries if is_homeroom[id(sheet)] else entries).append(found)
        if not entries and not homeroom_entries:
            warn(f'אף מורה לא מילאה דבר על "{roster[student_id]}" (ת.ז. {student_id}). '
                 "בדוח שלה יופיע: לא התקבלו נתונים מהמורות.")
        reports.append(
            StudentReport(
                student_id=student_id,
                name=roster[student_id],
                class_name=folder.name,
                homeroom=homeroom,
                entries=entries,
                homeroom_entries=homeroom_entries,
            )
        )

    return ClassResult(folder, reports, statuses, issues)

