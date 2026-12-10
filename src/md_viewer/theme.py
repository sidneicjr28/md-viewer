"""Turns AppSettings + the system palette into concrete colors and CSS."""
from dataclasses import dataclass

from PyQt6.QtGui import QColor, QPalette

from .settings import AppSettings, Tint


@dataclass(frozen=True)
class Theme:
    background: QColor  # alpha carries the configured opacity
    text: QColor
    link: QColor
    print_text: QColor  # body text in exported PDFs

    @property
    def is_dark(self) -> bool:
        return self.text.lightness() > 128

    def css(self, font_size: int) -> str:
        scheme = "dark" if self.is_dark else "light"
        return _CSS.format(scheme=scheme, text=self.text.name(), link=self.link.name(), size=font_size,
                           print_text=self.print_text.name(), print_link=_link_for(self.print_text).name())


PRESET_COLORS = {
    Tint.BLACK: "#000000",
    Tint.WHITE: "#ffffff",
    Tint.DARK_GRAY: "#2b2d31",
    Tint.LIGHT_GRAY: "#e4e6eb",
    Tint.NAVY: "#14213d",
    Tint.GREEN: "#1b3a2b",
    Tint.PURPLE: "#2d1b45",
    Tint.SEPIA: "#f4ecd8",
}


def _link_for(text: QColor) -> QColor:
    return QColor("#4493f8" if text.lightness() > 128 else "#0969da")


def build_theme(settings: AppSettings, palette: QPalette) -> Theme:
    system_bg = palette.color(QPalette.ColorRole.Base)
    if settings.tint in (Tint.SYSTEM, Tint.NONE):
        # With no tint the desktop shows through, so keep the system text color for legibility.
        base, text = QColor(system_bg), palette.color(QPalette.ColorRole.Text)
    else:
        base = QColor(settings.custom_color if settings.tint is Tint.CUSTOM else PRESET_COLORS[settings.tint])
        text = QColor("#e6edf3" if base.lightness() < 128 else "#1f2328")

    background = QColor(base)
    alpha = 0 if settings.tint is Tint.NONE else round(255 * settings.opacity / 100)
    background.setAlpha(alpha)
    return Theme(background=background, text=text, link=_link_for(text), print_text=QColor(settings.pdf_text_color))


_CSS = """
:root {{ color-scheme: {scheme}; }}
html, body {{ margin:0; background:transparent; color:{text}; font: {size}px/1.6 system-ui, "Noto Sans", sans-serif; }}
a {{ color:{link}; }}
#content {{ max-width: 860px; margin: 0 auto; padding: 28px 40px 60px; }}
h1, h2 {{ border-bottom: 1px solid color-mix(in srgb, currentColor 18%, transparent); padding-bottom:.3em; }}
img {{ max-width:100%; }}
table {{ border-collapse: collapse; }}
th, td {{ border:1px solid color-mix(in srgb, currentColor 25%, transparent); padding:4px 10px; }}
blockquote {{ margin:0; padding:0 1em; border-left:4px solid color-mix(in srgb, currentColor 30%, transparent); opacity:.85; }}
code {{ font-family: "JetBrains Mono", "Fira Code", monospace; font-size: .9em;
  background: color-mix(in srgb, currentColor 10%, transparent); padding: .15em .35em; border-radius: 4px; }}
pre code {{ background:none; padding:0; }}
pre {{ background:#0d1117; color:#e6edf3; padding:14px 16px; border-radius:8px; overflow:auto; font-size:13px; line-height:1.45; }}
li.task {{ list-style:none; margin-left:-1.4em; }}
@media print {{
  :root {{ color-scheme: light; }}
  html, body {{ color:{print_text}; }}
  a {{ color:{print_link}; }}
}}
"""
