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


def _choose(window, layer: str, class_name: str) -> None:
    window.layer_combo.setCurrentIndex(window.layer_combo.findData(layer))
    window.class_combo.setCurrentIndex(window.class_combo.findData(class_name))


def test_selection_survives_reload(app, sample_root):
    from student_report_generator.gui.main_window import MainWindow

    window = MainWindow()
    window.source_edit.setText(str(sample_root))
    window._reload_classes()
    _choose(window, "ט", "ט2")
    window._reload_classes()
    assert window.layer_combo.currentData() == "ט"
    assert window.class_combo.currentData() == "ט2"
    window.close()


def test_run_uses_only_the_selected_class(app, sample_root, tmp_path):
    """Regression: pressing the run button used to reset the choice to all layers."""
    from PySide6.QtCore import QEventLoop, QTimer

    from student_report_generator.generator import OutputMode
    from student_report_generator.gui.main_window import MainWindow

    window = MainWindow()
    window.source_edit.setText(str(sample_root))
    window.output_edit.setText(str(tmp_path))
    window._reload_classes()
    for button in window.mode_group.buttons():
        button.setChecked(button.property("mode") == OutputMode.CHECK_ONLY.value)
    _choose(window, "ט", "ט2")

    window._start()
    loop = QEventLoop()
    window._thread.finished.connect(loop.quit)
    QTimer.singleShot(20000, loop.quit)
    loop.exec()
    app.processEvents()

    classes = {window.status_table.item(r, 1).text() for r in range(window.status_table.rowCount())}
    assert classes == {"ט2"}
    assert window.layer_combo.currentData() == "ט"
    assert window.class_combo.currentData() == "ט2"
    assert window.class_combo.isEnabled()
    window.close()


def test_passwords_are_forgotten_unless_asked(app):
    from student_report_generator.gui.main_window import MainWindow

    window = MainWindow()
    saved = {k: window._settings.value(k) for k in ("passwords", "remember_passwords")}
    try:
        window._passwords, window._remember_passwords = ["1234"], False
        window._save_settings()
        assert window._settings.value("passwords") is None
        assert MainWindow()._passwords == []

        window._remember_passwords = True
        window._save_settings()
        again = MainWindow()
        assert again._passwords == ["1234"]
        assert "נשמרות" in again.passwords_label.text()
    finally:
        for key, value in saved.items():
            if value is None:
                window._settings.remove(key)
            else:
                window._settings.setValue(key, value)
        window.close()
