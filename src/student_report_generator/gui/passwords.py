"""Dialog for the passwords of Excel files that have a password to open."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
)


def parse_passwords(text: str) -> list[str]:
    """One password per line; blank lines are ignored, spaces inside a password kept."""
    return list(dict.fromkeys(line for line in text.splitlines() if line.strip()))


def describe(passwords: list[str], remembered: bool) -> str:
    if not passwords:
        return "אין סיסמאות"
    count = "סיסמה אחת" if len(passwords) == 1 else f"{len(passwords)} סיסמאות"
    return f"{count} ({'נשמרות במחשב' if remembered else 'רק עד סגירת התוכנה'})"


class PasswordsDialog(QDialog):
    def __init__(self, parent, passwords: list[str], remember: bool) -> None:
        super().__init__(parent)
        self.setWindowTitle("סיסמאות לקבצים מוגנים")
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(420, 300)
        layout = QVBoxLayout(self)
        intro = QLabel(
            "אם חלק מקובצי המורות מוגנים בסיסמה לפתיחה, כתבי כאן את הסיסמאות, אחת בכל שורה.\n"
            "התוכנה תנסה אותן על כל קובץ מוגן. הקבצים פותחים רק בזיכרון ולא משתנים.")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.edit = QPlainTextEdit("\n".join(passwords))
        self.edit.setLayoutDirection(Qt.LeftToRight)
        layout.addWidget(self.edit, stretch=1)
        self.remember = QCheckBox("לזכור את הסיסמאות במחשב הזה (לא מומלץ במחשב משותף)")
        self.remember.setChecked(remember)
        self.remember.setToolTip("הסיסמאות נשמרות בהגדרות התוכנה בלי הצפנה.")
        layout.addWidget(self.remember)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("אישור")
        buttons.button(QDialogButtonBox.Cancel).setText("ביטול")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def passwords(self) -> list[str]:
        return parse_passwords(self.edit.toPlainText())
