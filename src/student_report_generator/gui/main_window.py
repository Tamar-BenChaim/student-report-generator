"""Main window (PySide6). The whole UI is Hebrew and right-to-left."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QSettings, Qt, QThread, QUrl, Signal, Slot
from PySide6.QtGui import QBrush, QColor, QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..collector import discover_classes
from ..docx_writer import LogoError, check_logo
from ..generator import OutputMode, RunSummary, generate
from ..models import LOGO_SIZES, ClassFolder, ClassResult, ReportSettings
from .logo import prepare_logo, readable_suffixes
from .passwords import PasswordsDialog, describe, parse_passwords

ALL = "__all__"
WARN_COLOR = QColor("#FBEFD9")

STYLE = """
QMainWindow, QWidget { font-size: 10.5pt; }
QGroupBox { font-weight: bold; border: 1px solid #c9d3d1; border-radius: 6px;
            margin-top: 12px; padding-top: 6px; }
QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top right;
                   right: 10px; padding: 0 4px; }
QPushButton#primary { background: #1f6b5c; color: white; font-weight: bold;
                      padding: 8px 22px; border-radius: 5px; }
QPushButton#primary:disabled { background: #8fb5ad; }
QLabel#summary { font-weight: bold; }
"""


class Worker(QObject):
    """Runs :func:`generate` on a background thread."""

    progress = Signal(int, int, str)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, classes, mode, output_parent, settings, passwords=None):
        super().__init__()
        self._args = (classes, mode, output_parent, settings, list(passwords or []))
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    @Slot()
    def run(self) -> None:
        classes, mode, output_parent, settings, passwords = self._args
        try:
            summary = generate(
                classes, mode, output_parent, settings,
                on_progress=lambda done, total, name: self.progress.emit(done, total, name),
                should_stop=lambda: self._stop,
                passwords=passwords,
            )
        except Exception as exc:  # shown to the user instead of crashing the app
            self.failed.emit(str(exc))
            return
        self.finished.emit(summary)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"דוחות אסיפת הורים  {__version__}")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(STYLE)
        self.resize(980, 720)

        self._settings = QSettings("StudentReportGenerator", "StudentReportGenerator")
        self._classes: list[ClassFolder] = []
        self._thread: QThread | None = None
        self._worker: Worker | None = None
        self._last_output: Path | None = None
        self._passwords: list[str] = []
        self._remember_passwords = False

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.addWidget(self._build_folders_box())
        layout.addWidget(self._build_texts_box())
        layout.addWidget(self._build_run_box())
        layout.addWidget(self._build_results(), stretch=1)
        self.setCentralWidget(central)

        self._load_settings()

    # ----- layout -------------------------------------------------------

    def _folder_row(self, placeholder: str, slot) -> tuple[QWidget, QLineEdit]:
        row = QWidget()
        box = QHBoxLayout(row)
        box.setContentsMargins(0, 0, 0, 0)
        edit = QLineEdit()
        edit.setPlaceholderText(placeholder)
        edit.setLayoutDirection(Qt.LeftToRight)
        button = QPushButton("בחירה…")
        button.clicked.connect(slot)
        box.addWidget(edit, stretch=1)
        box.addWidget(button)
        return row, edit

    def _build_folders_box(self) -> QGroupBox:
        group = QGroupBox("תיקיות")
        form = QFormLayout(group)
        row, self.source_edit = self._folder_row(
            "התיקייה הראשית, שבתוכה תיקיות השכבות", self._choose_source)
        self.source_edit.editingFinished.connect(self._reload_classes)
        form.addRow("קובצי המורות:", row)
        row, self.output_edit = self._folder_row(
            "בתוכה תיווצר תיקייה חדשה לכל הפקה", self._choose_output)
        form.addRow("שמירת הדוחות:", row)

        row = QWidget()
        box = QHBoxLayout(row)
        box.setContentsMargins(0, 0, 0, 0)
        self.passwords_label = QLabel()
        self.passwords_button = QPushButton("סיסמאות…")
        self.passwords_button.clicked.connect(self._edit_passwords)
        box.addWidget(self.passwords_label, stretch=1)
        box.addWidget(self.passwords_button)
        form.addRow("קבצים מוגנים:", row)
        self._show_passwords()
        return group

    def _show_passwords(self) -> None:
        self.passwords_label.setText(describe(self._passwords, self._remember_passwords))

    def _edit_passwords(self) -> None:
        dialog = PasswordsDialog(self, self._passwords, self._remember_passwords)
        if dialog.exec():
            self._passwords = dialog.passwords()
            self._remember_passwords = dialog.remember.isChecked()
            self._show_passwords()
            self._save_settings()

    def _build_texts_box(self) -> QGroupBox:
        group = QGroupBox("כותרת הדוח")
        form = QFormLayout(group)
        self.institution_edit = QLineEdit()
        self.title_edit = QLineEdit()
        form.addRow("שם המוסד:", self.institution_edit)
        form.addRow("כותרת:", self.title_edit)

        row = QWidget()
        box = QHBoxLayout(row)
        box.setContentsMargins(0, 0, 0, 0)
        self.logo_edit = QLineEdit()
        self.logo_edit.setReadOnly(True)
        self.logo_edit.setPlaceholderText("ללא לוגו")
        self.logo_edit.setToolTip("הלוגו יופיע בפינה השמאלית העליונה של כל דוח")
        self.logo_edit.setLayoutDirection(Qt.LeftToRight)
        self.logo_preview = QLabel()
        self.logo_preview.setFixedSize(90, 36)
        self.logo_preview.setAlignment(Qt.AlignCenter)
        choose = QPushButton("בחירה…")
        choose.clicked.connect(self._choose_logo)
        self.logo_clear_button = QPushButton("הסרה")
        self.logo_clear_button.clicked.connect(lambda: self._set_logo(""))
        self.logo_size_combo = QComboBox()
        for key, text in (("small", "קטן"), ("medium", "בינוני"), ("large", "גדול")):
            width, height = LOGO_SIZES[key]
            self.logo_size_combo.addItem(text, key)
            self.logo_size_combo.setItemData(
                self.logo_size_combo.count() - 1,
                f"עד {width:g} ס\"מ רוחב ו־{height:g} ס\"מ גובה", Qt.ToolTipRole)
        box.addWidget(self.logo_edit, stretch=1)
        box.addWidget(self.logo_preview)
        box.addWidget(QLabel("גודל:"))
        box.addWidget(self.logo_size_combo)
        box.addWidget(choose)
        box.addWidget(self.logo_clear_button)
        form.addRow("לוגו:", row)
        return group

    def _choose_logo(self) -> None:
        start = self.logo_edit.text() or str(Path.home())
        patterns = " ".join(f"*.{suffix}" for suffix in readable_suffixes())
        path, _ = QFileDialog.getOpenFileName(self, "בחירת לוגו", start, f"תמונות ({patterns})")
        if not path:
            return
        try:
            usable = prepare_logo(Path(path))  # converts WEBP, SVG, TIFF ... to PNG
        except LogoError as exc:
            QMessageBox.warning(self, "לוגו", str(exc))
            return
        self._set_logo(str(usable))

    def _set_logo(self, path: str) -> None:
        self.logo_edit.setText(path)
        self.logo_clear_button.setEnabled(bool(path))
        pixmap = QPixmap(path) if path else QPixmap()
        if pixmap.isNull():
            self.logo_preview.clear()
        else:
            self.logo_preview.setPixmap(pixmap.scaled(
                self.logo_preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _build_run_box(self) -> QGroupBox:
        group = QGroupBox("הפקה")
        outer = QVBoxLayout(group)

        pick = QHBoxLayout()
        self.layer_combo = QComboBox()
        self.class_combo = QComboBox()
        self.layer_combo.currentIndexChanged.connect(self._fill_class_combo)
        pick.addWidget(QLabel("שכבה:"))
        pick.addWidget(self.layer_combo, stretch=1)
        pick.addSpacing(16)
        pick.addWidget(QLabel("כיתה:"))
        pick.addWidget(self.class_combo, stretch=1)
        outer.addLayout(pick)

        modes = QHBoxLayout()
        self.mode_group = QButtonGroup(self)
        for mode, text in (
            (OutputMode.PER_STUDENT, "קובץ Word לכל תלמידה"),
            (OutputMode.PER_CLASS, "קובץ Word אחד לכל כיתה (להדפסה)"),
            (OutputMode.CHECK_ONLY, "רק בדיקת מילוי"),
        ):
            radio = QRadioButton(text)
            radio.setProperty("mode", mode.value)
            self.mode_group.addButton(radio)
            modes.addWidget(radio)
        modes.addStretch(1)
        outer.addLayout(modes)

        actions = QHBoxLayout()
        self.run_button = QPushButton("צור דוחות")
        self.run_button.setObjectName("primary")
        self.run_button.clicked.connect(self._start)
        self.stop_button = QPushButton("עצירה")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop)
        self.progress = QProgressBar()
        self.progress.setTextVisible(True)
        self.progress.setValue(0)
        actions.addWidget(self.run_button)
        actions.addWidget(self.stop_button)
        actions.addWidget(self.progress, stretch=1)
        outer.addLayout(actions)
        return group

    def _build_results(self) -> QWidget:
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)

        top = QHBoxLayout()
        self.summary_label = QLabel("בחרי את התיקייה הראשית ולחצי \"צור דוחות\".")
        self.summary_label.setObjectName("summary")
        self.summary_label.setWordWrap(True)
        self.open_button = QPushButton("פתיחת תיקיית הדוחות")
        self.open_button.setEnabled(False)
        self.open_button.clicked.connect(self._open_output)
        top.addWidget(self.summary_label, stretch=1)
        top.addWidget(self.open_button)
        layout.addLayout(top)

        self.tabs = QTabWidget()
        self.status_table = QTableWidget(0, 6)
        self.status_table.setHorizontalHeaderLabels(
            ["שכבה", "כיתה", "מקצוע", "שם המורה", "מולא", "מצב"])
        self.status_table.verticalHeader().setVisible(False)
        self.status_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.status_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.status_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.status_table.setToolTip("לחיצה כפולה פותחת את קובץ המורה")
        self.status_table.cellDoubleClicked.connect(self._open_status_file)
        self.issues_list = QListWidget()
        self.issues_list.setWordWrap(True)
        self.tabs.addTab(self.status_table, "מצב מילוי")
        self.tabs.addTab(self.issues_list, "אזהרות")
        layout.addWidget(self.tabs)
        return box

    # ----- settings -----------------------------------------------------

    def _load_settings(self) -> None:
        s = self._settings
        self.source_edit.setText(s.value("source", ""))
        self.output_edit.setText(s.value("output", ""))
        self.institution_edit.setText(s.value("institution", ""))
        self.title_edit.setText(s.value("title", 'דו"ח לאסיפת הורים'))
        self._set_logo(s.value("logo", ""))
        size_index = self.logo_size_combo.findData(s.value("logo_size", "medium"))
        self.logo_size_combo.setCurrentIndex(max(0, size_index))
        self._remember_passwords = s.value("remember_passwords", False, type=bool)
        if self._remember_passwords:
            self._passwords = parse_passwords(s.value("passwords", ""))
        self._show_passwords()
        wanted = s.value("mode", OutputMode.PER_STUDENT.value)
        for button in self.mode_group.buttons():
            button.setChecked(button.property("mode") == wanted)
        self._reload_classes()

    def _save_settings(self) -> None:
        s = self._settings
        s.setValue("source", self.source_edit.text().strip())
        s.setValue("output", self.output_edit.text().strip())
        s.setValue("institution", self.institution_edit.text().strip())
        s.setValue("title", self.title_edit.text().strip())
        s.setValue("logo", self.logo_edit.text().strip())
        s.setValue("logo_size", self.logo_size_combo.currentData())
        s.setValue("mode", self._mode().value)
        s.setValue("remember_passwords", self._remember_passwords)
        if self._remember_passwords:
            s.setValue("passwords", "\n".join(self._passwords))
        else:
            s.remove("passwords")  # never leave an old password behind

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        self._save_settings()
        if self._worker:
            self._worker.stop()
        if self._thread:
            self._thread.quit()
            self._thread.wait(5000)
        super().closeEvent(event)

    # ----- folders & class selection -------------------------------------

    def _choose_source(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, "בחירת התיקייה הראשית", self.source_edit.text())
        if path:
            self.source_edit.setText(path)
            self._reload_classes()

    def _choose_output(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "בחירת תיקייה לשמירת הדוחות",
                                                self.output_edit.text())
        if path:
            self.output_edit.setText(path)

    def _reload_classes(self) -> None:
        """Re-read the class folders, keeping the current layer/class choice if it still exists."""
        wanted_layer = self.layer_combo.currentData()
        wanted_class = self.class_combo.currentData()
        text = self.source_edit.text().strip()
        self._classes = []
        if text:
            try:
                self._classes = discover_classes(Path(text))
            except OSError:
                self._classes = []
        self.layer_combo.blockSignals(True)
        self.layer_combo.clear()
        self.layer_combo.addItem("כל השכבות", ALL)
        for layer in dict.fromkeys(c.layer for c in self._classes):
            self.layer_combo.addItem(layer, layer)
        self.layer_combo.setCurrentIndex(max(0, self.layer_combo.findData(wanted_layer)))
        self.layer_combo.blockSignals(False)
        self._fill_class_combo(keep=wanted_class)
        if text and not self._classes:
            self.summary_label.setText("לא נמצאו תיקיות כיתות. בתיקייה הראשית צריכות להיות "
                                       "תיקיות שכבות, ובתוכן תיקיות כיתות.")
        elif self._classes:
            self.summary_label.setText(f"נמצאו {len(self._classes)} כיתות.")

    def _fill_class_combo(self, *_args, keep: str | None = None) -> None:
        """List the classes of the chosen layer; reselect ``keep`` if it is among them."""
        layer = self.layer_combo.currentData()
        self.class_combo.clear()
        if layer in (None, ALL):
            self.class_combo.addItem("כל הכיתות", ALL)
            self.class_combo.setEnabled(False)
            return
        self.class_combo.setEnabled(True)
        self.class_combo.addItem("כל הכיתות בשכבה", ALL)
        for folder in self._classes:
            if folder.layer == layer:
                self.class_combo.addItem(folder.name, folder.name)
        if keep is not None:
            self.class_combo.setCurrentIndex(max(0, self.class_combo.findData(keep)))

    def _selected_classes(self) -> list[ClassFolder]:
        layer = self.layer_combo.currentData()
        name = self.class_combo.currentData()
        return [
            c for c in self._classes
            if (layer in (None, ALL) or c.layer == layer)
            and (name in (None, ALL) or c.name == name)
        ]

    def _mode(self) -> OutputMode:
        checked = self.mode_group.checkedButton()
        return OutputMode(checked.property("mode")) if checked else OutputMode.PER_STUDENT

    # ----- running ------------------------------------------------------

    def _start(self) -> None:
        self._reload_classes()
        classes = self._selected_classes()
        mode = self._mode()
        if not classes:
            QMessageBox.warning(self, "אין כיתות", "לא נמצאו כיתות בתיקייה שנבחרה.")
            return
        output_parent: Path | None = None
        if mode is not OutputMode.CHECK_ONLY:
            text = self.output_edit.text().strip()
            if not text or not Path(text).is_dir():
                QMessageBox.warning(self, "חסרה תיקייה", "בחרי תיקייה לשמירת הדוחות.")
                return
            output_parent = Path(text)
        logo = Path(self.logo_edit.text()) if self.logo_edit.text().strip() else None
        if logo and mode is not OutputMode.CHECK_ONLY:
            try:
                check_logo(logo)
            except LogoError as exc:
                QMessageBox.warning(self, "לוגו", f"{exc}\nבחרי לוגו אחר או הסירי אותו.")
                return
        self._save_settings()

        settings = ReportSettings(
            institution=self.institution_edit.text().strip(),
            title=self.title_edit.text().strip(),
            logo=logo,
            logo_size=self.logo_size_combo.currentData(),
        )
        self.status_table.setRowCount(0)
        self.issues_list.clear()
        self.open_button.setEnabled(False)
        self.progress.setMaximum(len(classes))
        self.progress.setValue(0)
        self._set_running(True)

        self._thread = QThread(self)
        self._worker = Worker(classes, mode, output_parent, settings, self._passwords)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._cleanup_thread)
        self._thread.start()

    def _stop(self) -> None:
        if self._worker:
            self._worker.stop()
            self.summary_label.setText("עוצר אחרי הכיתה הנוכחית…")

    def _set_running(self, running: bool) -> None:
        self.run_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        for widget in (self.source_edit, self.output_edit, self.layer_combo,
                       self.passwords_button):
            widget.setEnabled(not running)
        all_layers = self.layer_combo.currentData() in (None, ALL)
        self.class_combo.setEnabled(not running and not all_layers)

    @Slot(int, int, str)
    def _on_progress(self, done: int, total: int, name: str) -> None:
        self.progress.setValue(done)
        if name:
            self.summary_label.setText(f"מעבד את כיתה {name} ({done + 1} מתוך {total})…")

    @Slot(object)
    def _on_finished(self, summary: RunSummary) -> None:
        self._set_running(False)
        for result in summary.classes:
            self._show_class(result)
        self._last_output = summary.output_dir
        self.open_button.setEnabled(summary.output_dir is not None)

        parts = []
        if summary.stopped:
            parts.append("ההפקה נעצרה.")
        else:
            parts.append("הסתיים.")
        if summary.output_dir is not None:
            parts.append(f"נוצרו {summary.documents} קבצים עבור {summary.students} תלמידות.")
        else:
            parts.append(f"נבדקו {len(summary.classes)} כיתות.")
        if summary.issues:
            parts.append(f"יש {len(summary.issues)} אזהרות.")
            self.tabs.setTabText(1, f"אזהרות ({len(summary.issues)})")
        else:
            self.tabs.setTabText(1, "אזהרות")
        self.summary_label.setText(" ".join(parts))

    @Slot(str)
    def _on_failed(self, message: str) -> None:
        self._set_running(False)
        self.summary_label.setText("ההפקה נכשלה.")
        QMessageBox.critical(self, "שגיאה", message)

    def _cleanup_thread(self) -> None:
        if self._worker:
            self._worker.deleteLater()
        if self._thread:
            self._thread.deleteLater()
        self._worker = None
        self._thread = None

    def _show_class(self, result: ClassResult) -> None:
        for status in result.statuses:
            row = self.status_table.rowCount()
            self.status_table.insertRow(row)
            values = [status.layer, status.class_name, status.subject, status.teacher,
                      f"{status.filled}/{status.total}", status.state]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.UserRole, str(status.path))
                if not status.is_complete:
                    item.setBackground(QBrush(WARN_COLOR))
                self.status_table.setItem(row, col, item)
        for issue in result.issues:
            self.issues_list.addItem(str(issue))

    # ----- opening files ------------------------------------------------

    def _open_output(self) -> None:
        if self._last_output:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._last_output)))

    def _open_status_file(self, row: int, _col: int) -> None:
        item = self.status_table.item(row, 0)
        if item:
            QDesktopServices.openUrl(QUrl.fromLocalFile(item.data(Qt.UserRole)))
