import logging
from pathlib import Path

from PyQt6.QtCore import QFileSystemWatcher, QObject, QTimer, pyqtSignal

log = logging.getLogger(__name__)


class Document(QObject):
    """The file being viewed: its path, its saved state and external changes."""

    changed_on_disk = pyqtSignal(str)
    path_changed = pyqtSignal(object)  # Path | None

    def __init__(self):
        super().__init__()
        self.path: Path | None = None
        self._saved_text = ""
        self._watcher = QFileSystemWatcher(self)
        self._watcher.fileChanged.connect(self._on_file_changed)

    def load(self, path: Path) -> str:
        text = path.read_text(encoding="utf-8", errors="replace")
        self._set_path(path.resolve())
        self._saved_text = text
        return text

    def save(self, text: str, path: Path | None = None) -> None:
        target = path or self.path
        if target is None:
            raise ValueError("no path to save to")
        # Unwatch while writing so our own save is not reported as an external change.
        self._unwatch()
        target.write_text(text, encoding="utf-8")
        self._saved_text = text
        self._set_path(target.resolve())

    def is_modified(self, text: str) -> bool:
        return text != self._saved_text

    @property
    def title(self) -> str:
        return self.path.name if self.path else "Untitled"

    def _set_path(self, path: Path) -> None:
        self._unwatch()
        self._watcher.addPath(str(path))
        if path != self.path:
            self.path = path
            self.path_changed.emit(path)

    def _unwatch(self) -> None:
        if files := self._watcher.files():
            self._watcher.removePaths(files)

    def _on_file_changed(self, name: str, retry: bool = True) -> None:
        path = Path(name)
        if not path.exists():
            # Editors that save via rename briefly remove the file; look again once it is back.
            if retry:
                QTimer.singleShot(300, lambda: self._on_file_changed(name, retry=False))
            return
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            log.warning("could not re-read %s after external change: %s", path, e)
            return
        self._watcher.addPath(name)
        if text != self._saved_text:
            self._saved_text = text
            self.changed_on_disk.emit(text)
