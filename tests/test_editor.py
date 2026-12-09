"""Tests for application launch, Notepad physical typing, cursor safety, Find/Replace, and Emoji system."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from core.emoji_data import CATEGORY_ORDER, search_emojis
from ui.settings_dialog import SettingsDialog


def test_app_launches_cleanly_with_expected_proportions(window_factory) -> None:
    win = window_factory()
    assert win.isVisible()
    assert win.editor.isVisible()
    assert win.virtual_keyboard.isVisible()
    assert not win.emoji_host.isVisible()
    assert not win.webcam_preview.isVisible()
    assert win.doc_manager.state.display_name == "Untitled.txt"
    # Notepad workspace must dominate vertical height over virtual keyboard
    assert win.workspace.height() >= win.virtual_keyboard.height()


def test_physical_keyboard_input_and_metrics(qapp, window_factory) -> None:
    win = window_factory()
    win.editor.setFocus()
    QTest.keyClicks(win.editor, "Hello AirType")
    qapp.processEvents()

    assert win.editor.toPlainText() == "Hello AirType"
    assert win.doc_manager.state.is_modified is True
    assert win.status_bar.words_label.text() == "Words: 2"
    assert win.status_bar.chars_label.text() == "Chars: 13"
    assert win.status_bar.cursor_label.text() == "Ln 1, Col 14"


def test_emoji_insertion_preserves_cursor_and_tracks_recents(qapp, window_factory) -> None:
    win = window_factory()
    win.editor.insert_text("Hello World")
    cursor = win.editor.textCursor()
    cursor.setPosition(5)
    win.editor.setTextCursor(cursor)

    # Open emoji panel and confirm cursor remains at position 5
    win.toggle_emoji_panel()
    qapp.processEvents()
    assert win.emoji_host.isVisible()
    assert win.editor.textCursor().position() == 5

    # Search and select rocket emoji
    win.emoji_panel.search_input.setText("rocket")
    qapp.processEvents()
    assert len(win.emoji_panel._emoji_buttons) >= 1
    first_btn, entry = win.emoji_panel._emoji_buttons[0]
    assert entry.char == "🚀"
    first_btn.click()
    qapp.processEvents()

    assert win.editor.toPlainText() == "Hello🚀 World"
    pos_after_emoji = win.editor.textCursor().position()
    assert pos_after_emoji > 5
    assert "🚀" in win.settings.recent_emojis
    assert win.settings.emoji_usage.get("🚀", 0) == 1

    # Close emoji panel and verify cursor stays intact for subsequent typing
    win.toggle_emoji_panel()
    qapp.processEvents()
    assert not win.emoji_host.isVisible()
    assert win.editor.textCursor().position() == pos_after_emoji
    win.editor.insert_text("!")
    assert win.editor.toPlainText() == "Hello🚀! World"


def test_emoji_panel_gesture_hover_and_select(qapp, window_factory) -> None:
    win = window_factory()
    win.toggle_emoji_panel()
    qapp.processEvents()
    assert win.emoji_host.isVisible()
    assert len(win.emoji_panel._emoji_buttons) > 0

    first_btn, entry = win.emoji_panel._emoji_buttons[0]
    center = first_btn.mapTo(win.emoji_panel, first_btn.rect().center())
    nx = center.x() / max(1, win.emoji_panel.width())
    ny = center.y() / max(1, win.emoji_panel.height())

    hit = win.emoji_panel.update_gesture_hover(nx, ny)
    assert hit is first_btn
    assert win.emoji_panel.activate_gesture_hovered() is True
    qapp.processEvents()
    assert entry.char in win.editor.toPlainText()


def test_emoji_catalog_covers_all_nine_categories() -> None:
    cat_ids = {cid for cid, _, _ in CATEGORY_ORDER}
    expected = {
        "recent",
        "frequent",
        "smileys",
        "people",
        "animals",
        "food",
        "travel",
        "activities",
        "objects",
        "symbols",
        "hearts",
    }
    assert cat_ids == expected
    assert any(e.char == "☕" for e in search_emojis("coffee"))


def test_find_and_replace_operations(qapp, window_factory) -> None:
    win = window_factory()
    win.editor.setPlainText("AirType makes writing fast. AirType is clean.")

    win.find_bar.open_bar(show_replace=True)
    win.find_bar.find_input.setText("AirType")
    qapp.processEvents()
    assert win.find_bar.match_count_label.text() == "1 of 2"

    win.find_bar.replace_input.setText("Studio")
    win.find_bar.replace_current()
    qapp.processEvents()
    assert win.editor.toPlainText() == "Studio makes writing fast. AirType is clean."

    win.find_bar.find_input.setText("AirType")
    win.find_bar.replace_input.setText("Note")
    replaced = win.find_bar.replace_all()
    qapp.processEvents()
    assert replaced == 1
    assert win.editor.toPlainText() == "Studio makes writing fast. Note is clean."


def test_theme_zoom_and_settings_dialog(qapp, window_factory) -> None:
    win = window_factory()
    initial_size = win.settings.font_size
    win.zoom_in()
    assert win.settings.font_size == initial_size + 1
    win.zoom_out()
    assert win.settings.font_size == initial_size

    win.toggle_theme()
    toggled_dark = win._palette.is_dark
    win.toggle_theme()
    assert win._palette.is_dark != toggled_dark

    dlg = SettingsDialog(win.settings, win)
    dlg.open_tab("keyboard")
    assert dlg.tabs.currentIndex() == 1
    dlg.key_size_combo.setCurrentIndex(dlg.key_size_combo.findData("large"))
    updated = dlg.collect_settings()
    assert updated.key_size == "large"
    dlg.close()


def test_toolbar_font_picker_and_editor_connectivity(qapp, window_factory) -> None:
    win = window_factory()
    assert win.toolbar.font_combo.count() >= 1
    win.toolbar.font_combo.setCurrentText("Consolas")
    qapp.processEvents()
    assert win.settings.font_family == "Consolas"
    assert "Consolas" in win.editor.font().families() or win.editor.font().family() == "Consolas"

    # Clicking virtual keys keeps Notepad cursor connected and visible
    win.virtual_keyboard.find_button_by_code("A").click()
    qapp.processEvents()
    assert win.editor.toPlainText() == "a"
