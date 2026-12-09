"""Turn any image Qt can read (WEBP, SVG, TIFF, ICO ...) into a logo Word accepts."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, QStandardPaths, Qt
from PySide6.QtGui import QImageReader

from ..docx_writer import LOGO_SUFFIXES, LogoError, check_logo

# Long side of a converted logo, in pixels: sharp when printed at 10 cm.
CONVERTED_LONG_SIDE = 1600


def readable_suffixes() -> list[str]:
    """Image extensions offered in the file dialog."""
    formats = {bytes(f).decode().lower() for f in QImageReader.supportedImageFormats()}
    wanted = {"png", "jpg", "jpeg", "gif", "bmp", "webp", "svg", "tif", "tiff", "ico"}
    return sorted(wanted & formats | {s.lstrip(".") for s in LOGO_SUFFIXES})


def default_store() -> Path:
    """Where converted logos are kept (the user's application data folder)."""
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def prepare_logo(path: Path, store: Path | None = None) -> Path:
    """Return a file Word can use: ``path`` itself, or a PNG copy of it in ``store``.

    Transparency is kept. Raises :class:`LogoError` with a Hebrew message if the
    image cannot be read.
    """
    if path.suffix.lower() in LOGO_SUFFIXES:
        check_logo(path)
        return path
    reader = QImageReader(str(path))
    size = reader.size()
    if size.isValid() and (path.suffix.lower() in {".svg", ".svgz"}
                           or max(size.width(), size.height()) > CONVERTED_LONG_SIDE):
        size.scale(QSize(CONVERTED_LONG_SIDE, CONVERTED_LONG_SIDE), Qt.KeepAspectRatio)
        reader.setScaledSize(size)
    image = reader.read()
    if image.isNull():
        raise LogoError("לא ניתן לקרוא את קובץ הלוגו. ייתכן שהוא פגום או מסוג שאינו נתמך.")
    target = (store or default_store()) / f"logo-{path.stem}.png"
    if not image.save(str(target), "PNG"):
        raise LogoError("לא ניתן לשמור עותק של הלוגו.")
    check_logo(target)
    return target

