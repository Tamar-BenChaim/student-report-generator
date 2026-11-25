"""Render the main window with sample data to docs/screenshot.png (used by the README)."""

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from student_report_generator.collector import discover_classes  # noqa: E402
from student_report_generator.generator import OutputMode, generate  # noqa: E402
from student_report_generator.gui.main_window import MainWindow  # noqa: E402
from student_report_generator.models import ReportSettings  # noqa: E402
from student_report_generator.sample_data import make_sample_tree  # noqa: E402

app = QApplication(sys.argv)
app.setLayoutDirection(Qt.RightToLeft)
with tempfile.TemporaryDirectory() as tmp:
    root = make_sample_tree(Path(tmp) / "school")
    window = MainWindow()
    window.source_edit.setText(str(root))
    window.output_edit.setText(str(Path(tmp) / "reports"))
    window.institution_edit.setText("מוסד לדוגמה")
    window.title_edit.setText('דו"ח לאסיפת הורים · מחצית א\'')
    window._reload_classes()
    summary = generate(discover_classes(root), OutputMode.CHECK_ONLY, None, ReportSettings())
    window.progress.setMaximum(len(summary.classes))
    window.progress.setValue(len(summary.classes))
    window._on_finished(summary)
    window.resize(1000, 760)
    window.show()
    app.processEvents()
    out = Path(__file__).resolve().parent.parent / "docs" / "screenshot.png"
    window.grab().save(str(out))
    print(f"Saved {out}")
