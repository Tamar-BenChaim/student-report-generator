"""Application entry point."""

from __future__ import annotations

import sys

APP_ID = "TamarBenChaim.StudentReportGenerator"


def _set_windows_app_id() -> None:
    """Let Windows group the app under its own taskbar icon instead of Python's."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except (AttributeError, OSError):
        pass


def main() -> int:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from .gui.main_window import MainWindow
    from .resources import icon_path

    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName("StudentReportGenerator")
    app.setLayoutDirection(Qt.RightToLeft)
    icon = icon_path()
    if icon:
        app.setWindowIcon(QIcon(str(icon)))
    window = MainWindow()
    window.show()
    return app.exec()
