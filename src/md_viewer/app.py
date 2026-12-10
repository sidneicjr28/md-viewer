import logging
import sys
from pathlib import Path

# QtWebEngine must be imported before the QApplication exists.
from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: F401
from PyQt6.QtGui import QGuiApplication, QIcon
from PyQt6.QtWidgets import QApplication

from .settings import SettingsModel, SettingsStore, ViewMode
from .ui.main_window import APP_NAME, MainWindow

DESKTOP_ID = "md-viewer"
ICON_FILE = Path(__file__).parent / "resources" / "md-viewer.svg"


class Application:
    """Owns the shared settings and every open window."""

    def __init__(self):
        self._settings = SettingsModel(SettingsStore())
        self._windows: list[MainWindow] = []

    def open_window(self, path: Path | None = None) -> None:
        window = MainWindow(self._settings, self.open_window)
        if path is None:
            window.set_view_mode(ViewMode.EDIT)  # a new document starts blank, ready to type
        elif not window.open_path(path):
            window.deleteLater()
            return
        window.destroyed.connect(lambda: self._windows.remove(window))
        self._windows.append(window)
        window.show()

    @property
    def has_windows(self) -> bool:
        return bool(self._windows)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    logging.basicConfig(level=logging.INFO, format="md-viewer: %(levelname)s %(message)s")
    QGuiApplication.setDesktopFileName(DESKTOP_ID)
    qt_app = QApplication(argv)
    qt_app.setApplicationName(DESKTOP_ID)
    qt_app.setApplicationDisplayName(APP_NAME)
    qt_app.setWindowIcon(QIcon.fromTheme(DESKTOP_ID, QIcon(str(ICON_FILE))))

    app = Application()
    paths = [Path(a) for a in argv[1:] if not a.startswith("-")]
    for path in paths or [None]:
        app.open_window(path)
    return qt_app.exec() if app.has_windows else 1
