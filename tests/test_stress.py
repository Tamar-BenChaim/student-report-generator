"""Run the full pipeline on the large edge-case dataset: nothing may crash."""

import runpy
import sys
from pathlib import Path

from student_report_generator.collector import discover_classes
from student_report_generator.generator import OutputMode, generate
from student_report_generator.models import ReportSettings

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "make_stress_data.py"


def test_stress_dataset(tmp_path, monkeypatch, capsys):
    root = tmp_path / "data"
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(root)])
    runpy.run_path(str(SCRIPT), run_name="__main__")

    classes = discover_classes(root)
    assert len(classes) == 15
    out = tmp_path / "out"
    out.mkdir()
    summary = generate(classes, OutputMode.PER_CLASS, out, ReportSettings("מוסד", "כותרת"))
    assert summary.students > 400
    assert summary.documents == 14  # the empty class produces no file
    messages = " ".join(str(i) for i in summary.issues)
    for expected in ("לא מולא", "שמות שונים", "בלי ת.ז.", "פגום", "Google Sheets",
                     "פורמט Excel ישן", "רק אצל", "אין בתיקייה"):
        assert expected in messages
