"""Plain data structures shared by the reader, collector, writers and GUI."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class StudentRow:
    """One student's line in a single teacher's sheet."""

    student_id: str
    name: str
    grades: str = ""
    strength: str = ""
    impression: str = ""

    @property
    def is_filled(self) -> bool:
        return bool(self.grades or self.strength or self.impression)


@dataclass
class TeacherSheet:
    """Everything read from one teacher's Excel file."""

    path: Path
    teacher: str
    subject: str
    homeroom: str
    rows: dict[str, StudentRow]
    warnings: list[str] = field(default_factory=list)


@dataclass
class ClassFolder:
    """A class folder on disk, e.g. ``<root>/ט/ט1``."""

    layer: str
    name: str
    path: Path


@dataclass
class SubjectEntry:
    """One row of a student's report table."""

    subject: str
    teacher: str
    grades: str = ""
    strength: str = ""
    impression: str = ""


@dataclass
class StudentReport:
    """All the data that goes into one student's report."""

    student_id: str
    name: str
    class_name: str
    homeroom: str
    entries: list[SubjectEntry]
    # The homeroom teacher's own subjects, printed in a separate table above the others.
    homeroom_entries: list[SubjectEntry] = field(default_factory=list)

    @property
    def has_data(self) -> bool:
        return bool(self.entries or self.homeroom_entries)


@dataclass
class FileStatus:
    """How completely one teacher filled in her file."""

    layer: str
    class_name: str
    subject: str
    teacher: str
    filled: int
    total: int
    path: Path

    @property
    def is_complete(self) -> bool:
        return self.total > 0 and self.filled >= self.total

    @property
    def state(self) -> str:
        if self.filled == 0:
            return "לא מולא"
        if self.filled < self.total:
            return f"חסרות {self.total - self.filled}"
        return "מלא"


@dataclass
class Issue:
    """A warning shown to the user (missing data, unreadable file, ...)."""

    class_name: str
    message: str

    def __str__(self) -> str:
        return f"{self.class_name}: {self.message}" if self.class_name else self.message


@dataclass
class ClassResult:
    """The outcome of processing one class folder."""

    folder: ClassFolder
    reports: list[StudentReport]
    statuses: list[FileStatus]
    issues: list[Issue]


# Largest box the logo may fill, in cm (width, height); the logo keeps its proportions.
LOGO_SIZES: dict[str, tuple[float, float]] = {
    "small": (5.0, 1.8),
    "medium": (7.5, 2.8),
    "large": (10.0, 3.7),
}


@dataclass
class ReportSettings:
    """What is printed at the top of every report."""

    institution: str = ""
    title: str = "דו\"ח לאסיפת הורים"
    logo: Path | None = None  # printed at the top left of every report page
    logo_size: str = "medium"  # a key of LOGO_SIZES
