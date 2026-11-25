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
from .reader import SUPPORTED_SUFFIXES, SheetFormatError, normalize_name, read_teacher_sheet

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


def build_class(folder: ClassFolder) -> ClassResult:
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
            sheet = read_teacher_sheet(path)
        except SheetFormatError as exc:
            warn(f'לא ניתן לקרוא את "{path.name}": {exc}')
            continue
        except Exception as exc:  # corrupt file, locked file, ...
            warn(f'שגיאה בפתיחת "{path.name}": {exc}')
            continue
        if not sheet.subject:
            sheet.subject = path.stem
            warn(f'בקובץ "{path.name}" לא מולא מקצוע. נלקח שם הקובץ.')
        for message in sheet.warnings:
            warn(f"{sheet.subject}: {message}")
        sheets.append(sheet)

    # The class roster is every ID that appears in at least one teacher's file.
    roster: dict[str, str] = {}
    homeroom = ""
    for sheet in sheets:
        homeroom = homeroom or sheet.homeroom
        for student_id, row in sheet.rows.items():
            known = roster.get(student_id)
            if known is None:
                roster[student_id] = row.name
            elif normalize_name(known) != normalize_name(row.name):
                who = sheet.teacher or sheet.path.name
                warn(f'ת.ז. {student_id} מופיעה בשם "{known}" ובקובץ של {who} בשם "{row.name}".')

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

    reports: list[StudentReport] = []
    for student_id in ordered_ids:
        entries = []
        for sheet in sheets:
            row = sheet.rows.get(student_id)
            entries.append(
                SubjectEntry(
                    subject=sheet.subject,
                    teacher=sheet.teacher,
                    grades=row.grades if row else "",
                    strength=row.strength if row else "",
                    impression=row.impression if row else "",
                )
            )
        reports.append(
            StudentReport(
                student_id=student_id,
                name=roster[student_id],
                class_name=folder.name,
                homeroom=homeroom,
                entries=entries,
            )
        )

    return ClassResult(folder, reports, statuses, issues)
