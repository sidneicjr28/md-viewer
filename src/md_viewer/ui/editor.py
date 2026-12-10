import re

from PyQt6.QtGui import QColor, QFont, QFontDatabase, QSyntaxHighlighter, QTextCharFormat
from PyQt6.QtWidgets import QFrame, QPlainTextEdit

from ..theme import Theme


def _fmt(color: str, bold=False, italic=False, mono=False) -> QTextCharFormat:
    f = QTextCharFormat()
    f.setForeground(QColor(color))
    if bold:
        f.setFontWeight(QFont.Weight.Bold)
    f.setFontItalic(italic)
    if mono:
        f.setFontFamilies(["JetBrains Mono", "Fira Code", "monospace"])
    return f


class MarkdownHighlighter(QSyntaxHighlighter):
    _FENCE = re.compile(r"^\s*(```|~~~)")
    _IN_FENCE = 1

    def __init__(self, document, dark: bool):
        super().__init__(document)
        self.set_dark(dark)

    def set_dark(self, dark: bool) -> None:
        accent, muted, code = ("#79c0ff", "#8b949e", "#ffa657") if dark else ("#0550ae", "#6e7781", "#953800")
        self._code = _fmt(code, mono=True)
        self._rules = [
            (re.compile(r"^#{1,6}\s.*$"), _fmt(accent, bold=True)),
            (re.compile(r"(\*\*|__)(?=\S).+?(?<=\S)\1"), _fmt("#d2a8ff" if dark else "#8250df", bold=True)),
            (re.compile(r"(?<![*_])([*_])(?=\S).+?(?<=\S)\1(?![*_])"), _fmt("#d2a8ff" if dark else "#8250df", italic=True)),
            (re.compile(r"`[^`]+`"), self._code),
            (re.compile(r"!?\[[^\]]*\]\([^)]*\)"), _fmt(accent)),
            (re.compile(r"^\s*([-*+]|\d+\.)\s"), _fmt(code, bold=True)),
            (re.compile(r"^\s*>.*$"), _fmt(muted, italic=True)),
        ]
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        in_fence = self.previousBlockState() == self._IN_FENCE
        if self._FENCE.match(text):
            self.setFormat(0, len(text), self._code)
            self.setCurrentBlockState(0 if in_fence else self._IN_FENCE)
            return
        if in_fence:
            self.setFormat(0, len(text), self._code)
            self.setCurrentBlockState(self._IN_FENCE)
            return
        self.setCurrentBlockState(0)
        for pattern, fmt in self._rules:
            for m in pattern.finditer(text):
                self.setFormat(m.start(), m.end() - m.start(), fmt)


class Editor(QPlainTextEdit):
    def __init__(self):
        super().__init__()
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self._highlighter = MarkdownHighlighter(self.document(), dark=True)
        self.setPlaceholderText("Start writing Markdown…")

    def apply_theme(self, theme: Theme, font_size: int) -> None:
        font = self.font()
        font.setPointSize(max(8, font_size - 4))
        self.setFont(font)
        # Background stays transparent: the window paints the tint behind everything.
        self.setStyleSheet(f"QPlainTextEdit {{ background: transparent; color: {theme.text.name()}; padding: 12px; }}")
        self._highlighter.set_dark(theme.is_dark)

    def scroll_ratio(self) -> float:
        bar = self.verticalScrollBar()
        return bar.value() / bar.maximum() if bar.maximum() else 0.0
