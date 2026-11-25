import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_window_lists_classes(app, sample_root):
    from student_report_generator.gui.main_window import MainWindow

    window = MainWindow()
    window.source_edit.setText(str(sample_root))
    window._reload_classes()
    layers = [window.layer_combo.itemText(i) for i in range(window.layer_combo.count())]
    assert layers == ["כל השכבות", "ט", "י"]
    window.layer_combo.setCurrentIndex(1)
    assert window.class_combo.count() == 3  # "all in layer" + ט1 + ט2
    window.class_combo.setCurrentIndex(2)
    assert [c.name for c in window._selected_classes()] == ["ט2"]
    window.close()
