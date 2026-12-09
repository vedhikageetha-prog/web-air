"""Tests for file management, UTF-8/emoji persistence, unsaved warnings, errors, and draft recovery."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from PySide6.QtWidgets import QMessageBox

from core.autosave_manager import AutosaveManager
from core.file_manager import (
    FileManager,
    FileNotFoundCustomError,
    UnsupportedFileFormatError,
)
from core.settings_manager import SettingsManager


def test_save_as_and_open_unicode_emoji_roundtrip(window_factory, tmp_path: Path, monkeypatch) -> None:
    win = window_factory()
    sample = "AirType Notes ✨\nLine 2: café, naïve, 日本語, emojis 🚀🔥🎉❤️\nEnd."
    win.editor.insert_text(sample)

    target = tmp_path / "unicode_test.txt"
    assert win.save_document_as(path_override=target)
    assert target.exists()
    assert win.doc_manager.state.file_path == target
    assert win.doc_manager.state.is_modified is False
    assert win.top_bar.doc_label.text() == "unicode_test.txt"

    # Modify and save directly
    win.editor.insert_text("\nAppended line 👍")
    assert win.doc_manager.state.is_modified is True
    assert win.save_document()
    assert win.doc_manager.state.is_modified is False

    # Open in a clean window and verify exact UTF-8 & emoji fidelity
    win2 = window_factory()
    assert win2.open_document(path_override=target)
    assert win2.editor.toPlainText() == sample + "\nAppended line 👍"
    assert win2.doc_manager.state.is_modified is False
    assert str(target) in win2.settings.recent_files
    assert win2.toolbar.btn_explorer.isEnabled() is True
    assert win2.toolbar.act_reveal_explorer.isEnabled() is True


    # Verify Explorer reveal launches Windows File Explorer selecting the saved file
    launched: list[list[str]] = []
    monkeypatch.setattr("ui.main_window.subprocess.Popen", lambda cmd: launched.append(cmd))
    win2.reveal_in_file_explorer()
    assert len(launched) == 1
    assert str(target) in " ".join(launched[0])


def test_export_as_txt_preserves_active_document(window_factory, tmp_path: Path) -> None:
    win = window_factory()
    original = tmp_path / "original.txt"
    exported = tmp_path / "exported_copy.txt"
    win.editor.insert_text("Main content 📝")
    assert win.save_document_as(path_override=original)

    assert win.export_as_txt(path_override=exported)
    assert exported.read_text(encoding="utf-8") == "Main content 📝"
    assert win.doc_manager.state.file_path == original


def test_unsaved_changes_warning_cancel_and_discard(window_factory, monkeypatch) -> None:
    win = window_factory()
    win.editor.insert_text("Unsaved work")
    assert win.doc_manager.state.is_modified is True

    # Simulate clicking Cancel on QMessageBox
    RealMsgBox = QMessageBox

    class FakeMsgBoxCancel:
        Icon = RealMsgBox.Icon
        ButtonRole = RealMsgBox.ButtonRole
        StandardButton = RealMsgBox.StandardButton

        def __init__(self, *_args, **_kwargs):
            self._buttons = []
            self._clicked = None

        def setIcon(self, *_a): pass
        def setWindowTitle(self, *_a): pass
        def setText(self, *_a): pass
        def setInformativeText(self, *_a): pass
        def setDefaultButton(self, *_a): pass

        def addButton(self, label, _role):
            btn = object()
            self._buttons.append((label, btn))
            return btn

        def exec(self):
            for label, btn in self._buttons:
                if label == "Cancel":
                    self._clicked = btn

        def clickedButton(self):
            return self._clicked

    monkeypatch.setattr("ui.main_window.QMessageBox", FakeMsgBoxCancel)
    assert win.new_document() is False
    assert win.editor.toPlainText() == "Unsaved work"

    # Simulate clicking Don't Save
    class FakeMsgBoxDiscard(FakeMsgBoxCancel):
        def exec(self):
            for label, btn in self._buttons:
                if label == "Don't Save":
                    self._clicked = btn

    monkeypatch.setattr("ui.main_window.QMessageBox", FakeMsgBoxDiscard)
    assert win.new_document() is True
    assert win.editor.toPlainText() == ""
    assert win.doc_manager.state.is_modified is False


def test_file_manager_error_handling(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundCustomError):
        FileManager.read_text_file(tmp_path / "missing.txt")

    pdf_file = tmp_path / "doc.pdf"
    pdf_file.write_bytes(b"%PDF-1.4 binary")
    with pytest.raises(UnsupportedFileFormatError):
        FileManager.read_text_file(pdf_file)

    binary_txt = tmp_path / "corrupt.txt"
    binary_txt.write_bytes(b"\xff\xfe\x00\x00invalid")
    with pytest.raises(UnsupportedFileFormatError):
        FileManager.read_text_file(binary_txt)


def test_invalid_settings_json_recovers_gracefully(tmp_path: Path) -> None:
    bad_path = tmp_path / "settings.json"
    bad_path.write_text("{broken json!!", encoding="utf-8")

    sm = SettingsManager(settings_path=bad_path)
    loaded = sm.load()
    assert loaded.font_size == 13
    assert len(sm.last_warnings) == 1

    bad_path.write_text(
        json.dumps({"theme": "neon-rainbow", "font_size": 999, "word_wrap": "yes"}),
        encoding="utf-8",
    )
    loaded2 = sm.load()
    assert loaded2.theme == "system"
    assert loaded2.font_size == 48
    assert loaded2.word_wrap is True
    assert len(sm.last_warnings) >= 3


def test_autosave_draft_never_overwrites_original_and_recovers(tmp_path: Path) -> None:
    orig_file = tmp_path / "notes.txt"
    orig_file.write_text("Saved version", encoding="utf-8")

    am = AutosaveManager(storage_dir=tmp_path / "drafts")
    assert am.save_draft("Unsaved newer draft 🚀", orig_file, cursor_position=7)
    assert orig_file.read_text(encoding="utf-8") == "Saved version"

    draft = am.load_draft()
    assert draft is not None
    assert draft.text == "Unsaved newer draft 🚀"
    assert draft.cursor_position == 7

    am.clear_draft()
    assert am.load_draft() is None
