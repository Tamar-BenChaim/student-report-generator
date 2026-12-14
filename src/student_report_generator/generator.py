"""Run a full generation: read classes, write documents and a summary workbook."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from .collector import build_class
from .docx_writer import check_logo, write_reports
from .models import ClassFolder, ClassResult, Issue, ReportSettings


class OutputMode(Enum):
    PER_STUDENT = "student"   # one Word file per student, in a folder per class
    PER_CLASS = "class"       # one Word file per class, one page per student
    CHECK_ONLY = "check"      # no documents, only the completeness check


@dataclass
class RunSummary:
    output_dir: Path | None
    documents: int = 0
    students: int = 0
    classes: list[ClassResult] = field(default_factory=list)
    stopped: bool = False

    @property
    def issues(self) -> list[Issue]:
        return [issue for result in self.classes for issue in result.issues]


ProgressCallback = Callable[[int, int, str], None]

_INVALID_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_WARN_FILL = PatternFill("solid", fgColor="FBEFD9")


def safe_filename(name: str) -> str:
    """Strip characters Windows does not allow in file names."""
    cleaned = _INVALID_CHARS.sub("", name).strip().rstrip(".")
    return cleaned or "ללא שם"


def new_output_dir(parent: Path, now: datetime | None = None) -> Path:
    stamp = (now or datetime.now()).strftime("%Y-%m-%d %H-%M")
    candidate = parent / f"דוחות אספה {stamp}"
    suffix = 2
    while candidate.exists():
        candidate = parent / f"דוחות אספה {stamp} ({suffix})"
        suffix += 1
    candidate.mkdir(parents=True)
    return candidate


def _write_class(result: ClassResult, mode: OutputMode, out: Path,
                 settings: ReportSettings) -> int:
    if not result.reports:
        return 0
    class_name = safe_filename(result.folder.name)
    if mode is OutputMode.PER_CLASS:
        write_reports(result.reports, out / f"{class_name} - כל התלמידות.docx", settings)
        return 1
    used: set[str] = set()
    for report in result.reports:
        stem = safe_filename(f"{result.folder.name} - {report.name}")
        if stem in used:  # two students with the same name
            stem = f"{stem} ({report.student_id[-4:]})"
        used.add(stem)
        write_reports([report], out / class_name / f"{stem}.docx", settings)
    return len(result.reports)


def write_summary(summary: RunSummary, path: Path) -> Path:
    """Save the completeness table and the warnings to an Excel file."""
    workbook = Workbook()
    status_sheet = workbook.active
    status_sheet.title = "מצב מילוי"
    status_sheet.sheet_view.rightToLeft = True
    status_sheet.append(["שכבה", "כיתה", "מקצוע", "שם המורה", "מולא", "מצב", "קובץ"])
    for result in summary.classes:
        for status in result.statuses:
            status_sheet.append([
                status.layer, status.class_name, status.subject, status.teacher,
                f"{status.filled}/{status.total}", status.state, str(status.path),
            ])
            if not status.is_complete:
                for cell in status_sheet[status_sheet.max_row]:
                    cell.fill = _WARN_FILL

    issues_sheet = workbook.create_sheet("אזהרות")
    issues_sheet.sheet_view.rightToLeft = True
    issues_sheet.append(["כיתה", "הודעה"])
    for issue in summary.issues:
        issues_sheet.append([issue.class_name, issue.message])

    for sheet, widths in ((status_sheet, [8, 8, 18, 18, 8, 12, 60]), (issues_sheet, [8, 100])):
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        sheet.freeze_panes = "A2"
        for index, width in enumerate(widths):
            sheet.column_dimensions[chr(ord("A") + index)].width = width

    workbook.save(path)
    return path


def generate(
    classes: list[ClassFolder],
    mode: OutputMode,
    output_parent: Path | None,
    settings: ReportSettings,
    on_progress: ProgressCallback | None = None,
    should_stop: Callable[[], bool] | None = None,
    passwords: list[str] | None = None,
) -> RunSummary:
    """Process ``classes`` one by one and write the requested output.

    ``output_parent`` is the folder in which a new, time-stamped folder is
    created. It is ignored (and may be ``None``) in ``CHECK_ONLY`` mode.
    ``passwords`` are tried on Excel files that have a password to open.
    """
    passwords = list(passwords or [])
    out: Path | None = None
    if mode is not OutputMode.CHECK_ONLY and settings.logo:
        check_logo(settings.logo)  # fail before creating any folder
    if mode is not OutputMode.CHECK_ONLY:
        if output_parent is None:
            raise ValueError("output_parent is required unless mode is CHECK_ONLY")
        out = new_output_dir(output_parent)

    summary = RunSummary(output_dir=out)
    total = len(classes)
    for index, folder in enumerate(classes):
        if should_stop and should_stop():
            summary.stopped = True
            break
        if on_progress:
            on_progress(index, total, folder.name)
        result = build_class(folder, passwords)
        summary.classes.append(result)
        summary.students += len(result.reports)
        if out is not None:
            summary.documents += _write_class(result, mode, out, settings)

    if on_progress:
        on_progress(len(summary.classes), total, "")
    if out is not None:
        write_summary(summary, out / "סיכום.xlsx")
    return summary
