import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtGui = pytest.importorskip("PySide6.QtGui")


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _image(path: Path, fmt: str, width=400, height=150) -> Path:
    image = QtGui.QImage(width, height, QtGui.QImage.Format_ARGB32)
    image.fill(QtGui.QColor(0, 0, 0, 0))  # transparent
    painter = QtGui.QPainter(image)
    painter.fillRect(20, 20, 100, 100, QtGui.QColor("black"))
    painter.end()
    assert image.save(str(path), fmt)
    return path


def test_png_is_used_as_is(app, tmp_path):
    from student_report_generator.gui.logo import prepare_logo

    png = _image(tmp_path / "logo.png", "PNG")
    assert prepare_logo(png, tmp_path / "store") == png


def test_webp_is_converted_to_png_keeping_transparency(app, tmp_path):
    from student_report_generator.gui.logo import prepare_logo

    if "webp" not in {bytes(f).decode() for f in QtGui.QImageWriter.supportedImageFormats()}:
        pytest.skip("this Qt build cannot write WEBP")
    store = tmp_path / "store"
    store.mkdir()
    result = prepare_logo(_image(tmp_path / "logo.webp", "WEBP"), store)
    assert result.parent == store and result.suffix == ".png"
    converted = QtGui.QImage(str(result))
    assert converted.width() == 400 and converted.hasAlphaChannel()
    assert converted.pixelColor(300, 100).alpha() == 0  # still transparent, not black


def test_unreadable_file_is_rejected(app, tmp_path):
    from student_report_generator.docx_writer import LogoError
    from student_report_generator.gui.logo import prepare_logo

    bad = tmp_path / "logo.webp"
    bad.write_bytes(b"not an image")
    with pytest.raises(LogoError):
        prepare_logo(bad, tmp_path)
