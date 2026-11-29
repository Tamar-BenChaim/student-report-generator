"""Locate files that ship next to the code (the application icon)."""

from __future__ import annotations

import sys
from pathlib import Path


def base_dir() -> Path:
    """Folder that holds ``assets/``.

    In a PyInstaller build, bundled files live under ``sys._MEIPASS``.
    When running from source, ``assets/`` is in the repository root.
    """
    bundled = getattr(sys, "_MEIPASS", None)
    if bundled:
        return Path(bundled)
    return Path(__file__).resolve().parents[2]


def icon_path() -> Path | None:
    """The application icon, or ``None`` if ``assets/app.ico`` was not added."""
    path = base_dir() / "assets" / "app.ico"
    return path if path.is_file() else None
