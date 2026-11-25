"""Render page 1 of a sample class report to docs/sample-report.png.

Needs LibreOffice (``soffice``) and Poppler (``pdftoppm``) on the PATH.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

from student_report_generator.collector import discover_classes
from student_report_generator.generator import OutputMode, generate
from student_report_generator.models import ReportSettings
from student_report_generator.sample_data import make_sample_tree

docs = Path(__file__).resolve().parent.parent / "docs"
with tempfile.TemporaryDirectory() as tmp:
    tmp_path = Path(tmp)
    root = make_sample_tree(tmp_path / "school")
    classes = [c for c in discover_classes(root) if c.name == "ט1"]
    settings = ReportSettings("מוסד לדוגמה", 'דו"ח לאסיפת הורים · מחצית א\'')
    summary = generate(classes, OutputMode.PER_CLASS, tmp_path, settings)
    docx = next(summary.output_dir.glob("*.docx"))
    shutil.copy(docx, tmp_path / "report.docx")
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp,
                    str(tmp_path / "report.docx")], check=True, capture_output=True)
    subprocess.run(["pdftoppm", "-r", "110", "-f", "1", "-l", "1", "-png", "-singlefile",
                    str(tmp_path / "report.pdf"), str(docs / "sample-report")], check=True)
# Keep only the top of the page (the rest is blank) if Pillow is available.
try:
    from PIL import Image

    image = Image.open(docs / "sample-report.png")
    image.crop((0, 0, image.width, int(image.height * 0.42))).save(docs / "sample-report.png")
except ImportError:
    pass
print(f"Saved {docs / 'sample-report.png'}")
