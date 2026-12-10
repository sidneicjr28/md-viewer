from dataclasses import replace

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                             QPushButton, QSlider, QSpinBox)

from ..settings import AppSettings, SettingsModel, Tint, ViewMode

_TINT_LABELS = {
    Tint.SYSTEM: "System color",
    Tint.BLACK: "Black",
    Tint.WHITE: "White",
    Tint.DARK_GRAY: "Dark gray",
    Tint.LIGHT_GRAY: "Light gray",
    Tint.NAVY: "Navy",
    Tint.GREEN: "Forest green",
    Tint.PURPLE: "Purple",
    Tint.SEPIA: "Sepia",
    Tint.CUSTOM: "Custom…",
    Tint.NONE: "None (fully transparent)",
}
_MODE_LABELS = {ViewMode.PREVIEW: "Preview", ViewMode.SPLIT: "Editor + preview", ViewMode.EDIT: "Editor"}


class ColorButton(QPushButton):
    """Shows a color swatch; clicking opens a color picker."""

    color_changed = pyqtSignal(str)

    def __init__(self, color: str, title: str):
        super().__init__()
        self._title = title
        self.clicked.connect(self._pick)
        self.set_color(color)

    @property
    def color(self) -> str:
        return self._color

    def set_color(self, color: str) -> None:
        self._color = color
        self.setText(color)
        self.setStyleSheet(f"background:{color}; color:{'#ffffff' if QColor(color).lightness() < 128 else '#000000'};")

    def _pick(self) -> None:
        picked = QColorDialog.getColor(QColor(self._color), self, self._title)
        if picked.isValid() and picked.name() != self._color:
            self.set_color(picked.name())
            self.color_changed.emit(self._color)


class SettingsDialog(QDialog):
    """Edits settings live; Cancel rolls back to what was there when it opened."""

    def __init__(self, model: SettingsModel, menu_bar_in_window: bool = True, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self._model = model
        self._original = model.current

        self._tint = self._combo(_TINT_LABELS, self._original.tint)
        self._custom = ColorButton(self._original.custom_color, "Background color")
        self._pdf_text = ColorButton(self._original.pdf_text_color, "PDF text color")
        self._opacity = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=100, value=self._original.opacity)
        self._font = QSpinBox(minimum=8, maximum=40, value=self._original.font_size, suffix=" px")
        self._mode = self._combo(_MODE_LABELS, self._original.view_mode)
        self._menu_bar = QCheckBox("Show menu bar (Ctrl+M toggles it)", checked=self._original.show_menu_bar)
        if not menu_bar_in_window:
            self._menu_bar.setEnabled(False)
            self._menu_bar.setToolTip("The menu is shown in your desktop's global menu")

        form = self._form = QFormLayout(self)
        form.addRow("Background", self._tint)
        form.addRow("Custom color", self._custom)
        form.addRow("Opacity", self._opacity)
        form.addRow("Preview font size", self._font)
        form.addRow("Open files in", self._mode)
        form.addRow("Menu", self._menu_bar)
        form.addRow("PDF text color", self._pdf_text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

        for signal in (self._tint.currentIndexChanged, self._opacity.valueChanged,
                       self._font.valueChanged, self._mode.currentIndexChanged, self._menu_bar.toggled,
                       self._custom.color_changed, self._pdf_text.color_changed):
            signal.connect(self._on_edit)
        self._sync_enabled()

    def accept(self) -> None:
        self._model.commit(self._settings())
        super().accept()

    def reject(self) -> None:
        self._model.preview(self._original)
        super().reject()

    @staticmethod
    def _combo(labels: dict, selected) -> QComboBox:
        box = QComboBox()
        for value, label in labels.items():
            box.addItem(label, value)
        box.setCurrentIndex(list(labels).index(selected))
        return box

    def _settings(self) -> AppSettings:
        return replace(self._original, tint=self._tint.currentData(), opacity=self._opacity.value(),
                       font_size=self._font.value(), view_mode=self._mode.currentData(),
                       show_menu_bar=self._menu_bar.isChecked(), custom_color=self._custom.color,
                       pdf_text_color=self._pdf_text.color)

    def _on_edit(self) -> None:
        self._sync_enabled()
        self._model.preview(self._settings())

    def _sync_enabled(self) -> None:
        self._opacity.setEnabled(self._tint.currentData() is not Tint.NONE)
        self._form.setRowVisible(self._custom, self._tint.currentData() is Tint.CUSTOM)
        self.adjustSize()
