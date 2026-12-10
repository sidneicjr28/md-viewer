from PyQt6.QtGui import QPalette

from md_viewer.settings import AppSettings, Tint
from md_viewer.theme import build_theme


def test_black_tint_is_dark_with_opacity():
    theme = build_theme(AppSettings(tint=Tint.BLACK, opacity=50), QPalette())
    assert theme.is_dark
    assert theme.background.alpha() == 128


def test_white_tint_is_light():
    assert not build_theme(AppSettings(tint=Tint.WHITE), QPalette()).is_dark


def test_no_tint_is_fully_transparent():
    assert build_theme(AppSettings(tint=Tint.NONE, opacity=100), QPalette()).background.alpha() == 0
