import logging
from dataclasses import replace
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QActionGroup, QKeySequence, QPainter
from PyQt6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox, QSplitter

from .. import __version__
from ..document import Document
from ..renderer import code_css, render_markdown
from ..settings import AppSettings, SettingsModel, ViewMode
from ..theme import Theme, build_theme
from .editor import Editor
from .preview import Preview
from .settings_dialog import SettingsDialog

log = logging.getLogger(__name__)

APP_NAME = "Md viewer"
AUTHOR = "sidneicjr28"
AUTHOR_URL = f"https://github.com/{AUTHOR}"
FILE_FILTER = "Markdown (*.md *.markdown *.mdown *.mkd);;All files (*)"
RENDER_DELAY_MS = 150


class MainWindow(QMainWindow):
    def __init__(self, settings: SettingsModel, open_window: Callable[[Path | None], None]):
        super().__init__()
        # Translucency must be set before the window is first shown; the tint is painted in paintEvent.
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._settings = settings
        self._open_window = open_window
        self._theme: Theme | None = None
        self._document = Document()
        self._editor = Editor()
        self._preview = Preview()
        self._render_timer = QTimer(self, singleShot=True, interval=RENDER_DELAY_MS, timeout=self._render)

        splitter = QSplitter()
        splitter.addWidget(self._editor)
        splitter.addWidget(self._preview)
        splitter.setChildrenCollapsible(False)
        self.setCentralWidget(splitter)
        self.resize(1100, 800)

        self._mode_actions: dict[ViewMode, QAction] = {}
        self._menu_bar_action: QAction | None = None
        self._build_menus()
        self._connect()
        self._apply_settings(settings.current)
        self.set_view_mode(settings.current.view_mode)
        self._refresh_title()

    # ------------------------------------------------------------------ public

    def open_path(self, path: Path) -> bool:
        try:
            text = self._document.load(path)
        except OSError as e:
            log.error("cannot open %s: %s", path, e)
            QMessageBox.warning(self, APP_NAME, f"Could not open {path}:\n{e.strerror or e}")
            return False
        self._set_text(text)
        return True

    def set_view_mode(self, mode: ViewMode) -> None:
        self._editor.setVisible(mode is not ViewMode.PREVIEW)
        self._preview.setVisible(mode is not ViewMode.EDIT)
        self._mode_actions[mode].setChecked(True)
        (self._editor if mode is ViewMode.EDIT else self._preview).setFocus()

    # ------------------------------------------------------------------ Qt overrides

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.fillRect(self.rect(), self._theme.background)

    def closeEvent(self, event) -> None:
        event.setAccepted(self._confirm_discard())

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        for url in event.mimeData().urls():
            if url.isLocalFile():
                self._open_in_place_or_new(Path(url.toLocalFile()))

    # ------------------------------------------------------------------ setup

    def _connect(self) -> None:
        self.setAcceptDrops(True)
        self._editor.textChanged.connect(self._render_timer.start)
        self._editor.textChanged.connect(self._refresh_title)
        self._editor.verticalScrollBar().valueChanged.connect(self._sync_scroll)
        self._preview.open_markdown.connect(self._open_window)
        self._document.path_changed.connect(self._on_path_changed)
        self._document.changed_on_disk.connect(self._on_changed_on_disk)
        self._settings.changed.connect(self._apply_settings)

    def _build_menus(self) -> None:
        bar = self.menuBar()
        bar.setNativeMenuBar(True)  # exported to the Plasma global menu when one is present
        in_window = not bar.isNativeMenuBar()  # False only when a global menu took it

        file = bar.addMenu("&File")
        self._action(file, "&New", QKeySequence.StandardKey.New, lambda: self._open_window(None))
        self._action(file, "&Open…", QKeySequence.StandardKey.Open, self._ask_open)
        file.addSeparator()
        self._action(file, "&Save", QKeySequence.StandardKey.Save, self._save)
        self._action(file, "Save &As…", QKeySequence.StandardKey.SaveAs, self._save_as)
        file.addSeparator()
        self._action(file, "Export as &HTML…", None, self._export_html)
        self._action(file, "Export as &PDF…", "Ctrl+P", self._export_pdf)
        file.addSeparator()
        self._action(file, "&Close", QKeySequence.StandardKey.Close, self.close)
        self._action(file, "&Quit", QKeySequence.StandardKey.Quit, QApplication.closeAllWindows)

        edit = bar.addMenu("&Edit")
        self._action(edit, "&Undo", QKeySequence.StandardKey.Undo, self._editor.undo)
        self._action(edit, "&Redo", QKeySequence.StandardKey.Redo, self._editor.redo)
        edit.addSeparator()
        self._action(edit, "Cu&t", QKeySequence.StandardKey.Cut, self._editor.cut)
        self._action(edit, "&Copy", QKeySequence.StandardKey.Copy, self._copy)
        self._action(edit, "&Paste", QKeySequence.StandardKey.Paste, self._editor.paste)
        self._action(edit, "Select &All", QKeySequence.StandardKey.SelectAll, self._editor.selectAll)

        view = bar.addMenu("&View")
        group = QActionGroup(self)
        for mode, label, key in ((ViewMode.PREVIEW, "&Preview", "Ctrl+1"),
                                 (ViewMode.SPLIT, "Editor + p&review", "Ctrl+2"),
                                 (ViewMode.EDIT, "&Editor", "Ctrl+3")):
            action = self._action(view, label, key, lambda _=False, m=mode: self.set_view_mode(m))
            action.setCheckable(True)
            group.addAction(action)
            self._mode_actions[mode] = action
        self._action(view, "&Toggle editor", "Ctrl+E", self._toggle_editor)
        view.addSeparator()
        self._action(view, "Zoom &In", QKeySequence.StandardKey.ZoomIn, lambda: self._zoom(+1))
        self._action(view, "Zoom &Out", QKeySequence.StandardKey.ZoomOut, lambda: self._zoom(-1))
        if in_window:
            view.addSeparator()
            self._menu_bar_action = self._action(view, "Show &Menu Bar", "Ctrl+M", self._toggle_menu_bar)
            self._menu_bar_action.setCheckable(True)

        settings = bar.addMenu("&Settings")
        self._action(settings, "&Configure Md viewer…", QKeySequence.StandardKey.Preferences,
                     lambda: SettingsDialog(self._settings, in_window, self).exec())

        help_menu = bar.addMenu("&Help")
        self._action(help_menu, f"&About {APP_NAME}", None, self._about)

    def _about(self) -> None:
        QMessageBox.about(self, f"About {APP_NAME}", (
            f"<b>{APP_NAME}</b> {__version__}<br>A light Markdown viewer and editor.<br><br>"
            f"By <a href='{AUTHOR_URL}'>@{AUTHOR}</a>"))

    def _action(self, menu, text, shortcut, slot) -> QAction:
        action = menu.addAction(text)
        if shortcut is not None:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(slot)
        self.addAction(action)  # keeps the shortcut working while the menu bar is hidden
        return action

    # ------------------------------------------------------------------ behaviour

    def _apply_settings(self, settings: AppSettings) -> None:
        self._theme = build_theme(settings, self.palette())
        self._preview.set_css(self._theme.css(settings.font_size))
        self._editor.apply_theme(self._theme, settings.font_size)
        if self._menu_bar_action is not None:
            self.menuBar().setVisible(settings.show_menu_bar)
            self._menu_bar_action.setChecked(settings.show_menu_bar)
        self.update()

    def _toggle_menu_bar(self) -> None:
        current = self._settings.current
        self._settings.commit(replace(current, show_menu_bar=not current.show_menu_bar))

    def _render(self) -> None:
        self._preview.set_body(render_markdown(self._editor.toPlainText()))
        self._sync_scroll()

    def _sync_scroll(self) -> None:
        if self._editor.isVisible():
            self._preview.scroll_to_ratio(self._editor.scroll_ratio())

    def _set_text(self, text: str) -> None:
        self._editor.setPlainText(text)
        self._render_timer.stop()
        self._render()
        self._refresh_title()

    def _refresh_title(self) -> None:
        dirty = "*" if self._document.is_modified(self._editor.toPlainText()) else ""
        self.setWindowTitle(f"{self._document.title}{dirty} — {APP_NAME}")

    def _on_path_changed(self, path: Path) -> None:
        self._preview.set_base_dir(path.parent)
        self._refresh_title()

    def _on_changed_on_disk(self, text: str) -> None:
        # Only follow the file while the user has no edits of their own to lose.
        if self._editor.toPlainText() != text and not self._editor.document().isModified():
            self._set_text(text)

    def _toggle_editor(self) -> None:
        current = next(m for m, a in self._mode_actions.items() if a.isChecked())
        self.set_view_mode(ViewMode.PREVIEW if current is not ViewMode.PREVIEW else ViewMode.SPLIT)

    def _zoom(self, step: int) -> None:
        self._settings.commit(replace(self._settings.current, font_size=self._settings.current.font_size + step))

    def _copy(self) -> None:
        if self._editor.hasFocus():
            self._editor.copy()
        else:
            self._preview.page().triggerAction(self._preview.page().WebAction.Copy)

    # ------------------------------------------------------------------ files

    def _ask_open(self) -> None:
        name, _ = QFileDialog.getOpenFileName(self, "Open", str(self._start_dir()), FILE_FILTER)
        if name:
            self._open_in_place_or_new(Path(name))

    def _open_in_place_or_new(self, path: Path) -> None:
        if self._document.path is None and not self._editor.toPlainText():
            self.open_path(path)
        else:
            self._open_window(path)

    def _save(self) -> bool:
        if self._document.path is None:
            return self._save_as()
        return self._write(None)

    def _save_as(self) -> bool:
        suggested = self._start_dir() / (self._document.path.name if self._document.path else "Untitled.md")
        name, _ = QFileDialog.getSaveFileName(self, "Save as", str(suggested), FILE_FILTER)
        if not name:
            return False
        path = Path(name)
        return self._write(path if path.suffix else path.with_suffix(".md"))

    def _write(self, path: Path | None) -> bool:
        try:
            self._document.save(self._editor.toPlainText(), path)
        except OSError as e:
            log.error("cannot save %s: %s", path or self._document.path, e)
            QMessageBox.warning(self, APP_NAME, f"Could not save:\n{e.strerror or e}")
            return False
        self._editor.document().setModified(False)
        self._refresh_title()
        return True

    def _export_html(self) -> None:
        name, _ = QFileDialog.getSaveFileName(self, "Export HTML", str(self._export_name(".html")), "HTML (*.html)")
        if not name:
            return
        css = self._theme.css(self._settings.current.font_size) + code_css() + \
            f"body {{ background: {self._theme.background.name()}; }}"
        body = render_markdown(self._editor.toPlainText())
        html = (f"<!doctype html><html><head><meta charset='utf-8'><title>{self._document.title}</title>"
                f"<style>{css}</style></head><body><div id='content'>{body}</div></body></html>")
        try:
            Path(name).write_text(html, encoding="utf-8")
        except OSError as e:
            QMessageBox.warning(self, APP_NAME, f"Could not export:\n{e.strerror or e}")

    def _export_pdf(self) -> None:
        name, _ = QFileDialog.getSaveFileName(self, "Export PDF", str(self._export_name(".pdf")), "PDF (*.pdf)")
        if name:
            self._preview.page().printToPdf(name)

    def _export_name(self, suffix: str) -> Path:
        return self._start_dir() / Path(self._document.title).with_suffix(suffix).name

    def _start_dir(self) -> Path:
        return self._document.path.parent if self._document.path else Path.home()

    def _confirm_discard(self) -> bool:
        if not self._document.is_modified(self._editor.toPlainText()):
            return True
        answer = QMessageBox.question(
            self, APP_NAME, f"Save changes to {self._document.title}?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Save:
            return self._save()
        return answer == QMessageBox.StandardButton.Discard
