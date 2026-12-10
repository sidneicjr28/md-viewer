"""Turns AppSettings + the system palette into concrete colors and CSS."""
from dataclasses import dataclass

from PyQt6.QtGui import QColor, QPalette

from .settings import AppSettings, Tint


@dataclass(frozen=True)
class Theme:
    background: QColor  # alpha carries the configured opacity
    text: QColor
    link: QColor

    @property
    def is_dark(self) -> bool:
        return self.text.lightness() > 128

    def css(self, font_size: int) -> str:
        scheme = "dark" if self.is_dark else "light"
        return _CSS.format(scheme=scheme, text=self.text.name(), link=self.link.name(), size=font_size)


def build_theme(settings: AppSettings, palette: QPalette) -> Theme:
    system_bg = palette.color(QPalette.ColorRole.Base)
    system_text = palette.color(QPalette.ColorRole.Text)
    base = {
        Tint.SYSTEM: system_bg,
        Tint.BLACK: QColor("#000000"),
        Tint.WHITE: QColor("#ffffff"),
        Tint.NONE: QColor(system_bg),
    }[settings.tint]
    # With no tint the desktop shows through, so keep the system text color for legibility.
    text = system_text if settings.tint in (Tint.SYSTEM, Tint.NONE) else QColor(
        "#e6edf3" if settings.tint is Tint.BLACK else "#1f2328")
    link = QColor("#4493f8" if text.lightness() > 128 else "#0969da")

    background = QColor(base)
    alpha = 0 if settings.tint is Tint.NONE else round(255 * settings.opacity / 100)
    background.setAlpha(alpha)
    return Theme(background=background, text=text, link=link)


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
"""
