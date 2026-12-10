import re
from dataclasses import asdict, dataclass, fields
from enum import Enum

from PyQt6.QtCore import QObject, QSettings, pyqtSignal


class Tint(str, Enum):
    SYSTEM = "system"
    BLACK = "black"
    WHITE = "white"
    DARK_GRAY = "dark_gray"
    LIGHT_GRAY = "light_gray"
    NAVY = "navy"
    GREEN = "green"
    PURPLE = "purple"
    SEPIA = "sepia"
    CUSTOM = "custom"
    NONE = "none"


class ViewMode(str, Enum):
    PREVIEW = "preview"
    SPLIT = "split"
    EDIT = "edit"


@dataclass(frozen=True)
class AppSettings:
    tint: Tint = Tint.SYSTEM
    opacity: int = 100  # percent; 0 = fully transparent background
    view_mode: ViewMode = ViewMode.PREVIEW
    font_size: int = 15
    show_menu_bar: bool = True  # ignored when the desktop provides a global menu
    custom_color: str = "#1e1e2e"  # background when tint is CUSTOM
    pdf_text_color: str = "#000000"  # PDFs go on white paper, whatever the window looks like

    def __post_init__(self):
        object.__setattr__(self, "opacity", max(0, min(100, int(self.opacity))))
        object.__setattr__(self, "font_size", max(8, min(40, int(self.font_size))))
        for name in ("custom_color", "pdf_text_color"):
            value = str(getattr(self, name)).lower()
            if not _HEX_COLOR.fullmatch(value):
                value = next(f.default for f in fields(self) if f.name == name)
            object.__setattr__(self, name, value)


_HEX_COLOR = re.compile(r"#[0-9a-f]{6}")


def _parse_bool(raw) -> bool:
    # QSettings hands booleans back as "true"/"false" strings from INI files, and bool("false") is True.
    if isinstance(raw, bool):
        return raw
    if str(raw).lower() in ("true", "1"):
        return True
    if str(raw).lower() in ("false", "0"):
        return False
    raise ValueError(raw)


class SettingsStore:
    """Persists AppSettings; the only place that knows about QSettings keys."""

    def __init__(self, qsettings: QSettings | None = None):
        self._qs = qsettings or QSettings("md-viewer", "md-viewer")

    def load(self) -> AppSettings:
        defaults = AppSettings()
        values = {}
        for f in fields(AppSettings):
            raw = self._qs.value(f.name, getattr(defaults, f.name))
            try:
                values[f.name] = _parse_bool(raw) if f.type is bool else f.type(raw)
            except (ValueError, TypeError):
                values[f.name] = getattr(defaults, f.name)
        return AppSettings(**values)

    def save(self, settings: AppSettings) -> None:
        for key, value in asdict(settings).items():
            self._qs.setValue(key, value.value if isinstance(value, Enum) else value)
        self._qs.sync()


class SettingsModel(QObject):
    """Shared, observable settings: every window listens to `changed`."""

    changed = pyqtSignal(object)  # AppSettings

    def __init__(self, store: SettingsStore):
        super().__init__()
        self._store = store
        self._current = store.load()

    @property
    def current(self) -> AppSettings:
        return self._current

    def preview(self, settings: AppSettings) -> None:
        """Apply without saving, for live feedback while a dialog is open."""
        if settings != self._current:
            self._current = settings
            self.changed.emit(settings)

    def commit(self, settings: AppSettings) -> None:
        self.preview(settings)
        self._store.save(settings)
