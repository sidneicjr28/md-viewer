import json
from pathlib import Path

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PyQt6.QtWebEngineWidgets import QWebEngineView

from ..renderer import code_css

MARKDOWN_SUFFIXES = {".md", ".markdown", ".mdown", ".mkd"}

_SHELL = """<!doctype html><html><head><meta charset="utf-8">
<style id="theme"></style><style>{code}</style></head>
<body><div id="content"></div></body></html>"""


class _LinkPage(QWebEnginePage):
    """Keeps the preview on the document: links go to the browser or open as new documents."""

    open_markdown = pyqtSignal(Path)

    def acceptNavigationRequest(self, url: QUrl, nav_type, is_main_frame: bool) -> bool:
        if nav_type != QWebEnginePage.NavigationType.NavigationTypeLinkClicked:
            return True
        if url.matches(self.url(), QUrl.UrlFormattingOption.RemoveFragment):
            return True  # in-page anchor, e.g. a table of contents
        if url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in MARKDOWN_SUFFIXES:
            self.open_markdown.emit(Path(url.toLocalFile()))
        else:
            QDesktopServices.openUrl(url)
        return False


class Preview(QWebEngineView):
    """Renders HTML bodies into a fixed shell, updating in place so scrolling is kept."""

    open_markdown = pyqtSignal(Path)

    def __init__(self):
        super().__init__()
        page = _LinkPage(self)
        page.open_markdown.connect(self.open_markdown)
        page.setBackgroundColor(Qt.GlobalColor.transparent)
        self.setPage(page)
        # READMEs mix relative images with remote badges. Enabling remote access alone makes
        # Chromium drop file:// images, so both are set explicitly.
        attr = QWebEngineSettings.WebAttribute
        self.settings().setAttribute(attr.LocalContentCanAccessRemoteUrls, True)
        self.settings().setAttribute(attr.LocalContentCanAccessFileUrls, True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self._ready = False
        self._body = ""
        self._css = ""
        self._base_dir: Path | None = None
        self._shell_url = QUrl()
        self.loadFinished.connect(self._on_loaded)
        self._load_shell()

    def set_base_dir(self, directory: Path) -> None:
        """Relative links and images resolve against this folder."""
        if directory != self._base_dir:
            self._base_dir = directory
            self._load_shell()

    def set_body(self, html: str) -> None:
        self._body = html
        self._run(f"document.getElementById('content').innerHTML = {json.dumps(html)};")

    def set_css(self, css: str) -> None:
        self._css = css
        self._run(f"document.getElementById('theme').textContent = {json.dumps(css)};")

    def scroll_to_ratio(self, ratio: float) -> None:
        self._run(f"window.scrollTo(0, {ratio:.4f} * (document.documentElement.scrollHeight - innerHeight));")

    def _load_shell(self) -> None:
        self._ready = False
        self._shell_url = QUrl.fromLocalFile(f"{self._base_dir or Path.home()}/")
        self.setHtml(_SHELL.format(code=code_css()), self._shell_url)

    def _on_loaded(self, ok: bool) -> None:
        # A superseded shell (base folder changed mid-load) may still report in; ignore it.
        self._ready = ok and self.url() == self._shell_url
        if self._ready:
            self.set_css(self._css)
            self.set_body(self._body)

    def _run(self, script: str) -> None:
        if self._ready:
            self.page().runJavaScript(script)
