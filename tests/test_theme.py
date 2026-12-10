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


def test_custom_color_picks_readable_text():
    assert build_theme(AppSettings(tint=Tint.CUSTOM, custom_color="#102030"), QPalette()).is_dark
    assert not build_theme(AppSettings(tint=Tint.CUSTOM, custom_color="#f0f0e0"), QPalette()).is_dark


def test_every_preset_has_a_color():
    for tint in Tint:
        build_theme(AppSettings(tint=tint), QPalette())


def test_pdf_text_is_black_by_default_even_on_dark_backgrounds():
    css = build_theme(AppSettings(tint=Tint.BLACK), QPalette()).css(15)
    assert "@media print" in css and "color:#000000" in css.split("@media print")[1]
