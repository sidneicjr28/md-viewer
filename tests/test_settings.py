import pytest
from PyQt6.QtCore import QSettings

from md_viewer.settings import AppSettings, SettingsModel, SettingsStore, Tint, ViewMode


@pytest.fixture
def store(tmp_path):
    return SettingsStore(QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat))


def test_round_trip(store):
    saved = AppSettings(tint=Tint.BLACK, opacity=40, view_mode=ViewMode.SPLIT, font_size=18,
                        show_menu_bar=False, custom_color="#123456", pdf_text_color="#333333")
    store.save(saved)
    assert store.load() == saved


def test_defaults_when_empty(store):
    assert store.load() == AppSettings()


def test_bad_values_fall_back(store):
    store._qs.setValue("tint", "plaid")
    store._qs.setValue("opacity", "lots")
    store._qs.setValue("show_menu_bar", "maybe")
    store._qs.setValue("pdf_text_color", "blackish")
    assert store.load() == AppSettings()


def test_values_are_clamped():
    assert AppSettings(opacity=150, font_size=2) == AppSettings(opacity=100, font_size=8)


def test_model_preview_emits_but_does_not_save(store):
    model = SettingsModel(store)
    seen = []
    model.changed.connect(seen.append)
    model.preview(AppSettings(opacity=10))
    assert seen == [AppSettings(opacity=10)]
    assert store.load() == AppSettings()
    model.commit(AppSettings(opacity=10))
    assert store.load().opacity == 10


def test_menu_bar_flag_survives_reload_from_disk(tmp_path):
    path = str(tmp_path / "s.ini")
    SettingsStore(QSettings(path, QSettings.Format.IniFormat)).save(AppSettings(show_menu_bar=False))
    assert SettingsStore(QSettings(path, QSettings.Format.IniFormat)).load().show_menu_bar is False
