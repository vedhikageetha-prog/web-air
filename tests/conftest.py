"""Shared pytest fixtures for isolated settings, autosave, and QApplication lifecycle."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Ensure AirType root is importable
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from core.autosave_manager import AutosaveManager
from core.settings_manager import SettingsManager
from ui.main_window import AirTypeMainWindow


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Provide a single QApplication instance across the entire test session."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def window_factory(qapp: QApplication, tmp_path: Path):
    """Create isolated AirTypeMainWindow instances backed by temporary storage."""
    created: list[AirTypeMainWindow] = []

    def _make(check_recovery: bool = False) -> AirTypeMainWindow:
        sm = SettingsManager(settings_path=tmp_path / "settings.json")
        am = AutosaveManager(storage_dir=tmp_path / "drafts")
        win = AirTypeMainWindow(
            settings_manager=sm,
            autosave_manager=am,
            check_recovery_on_start=check_recovery,
        )
        win.show()
        qapp.processEvents()
        created.append(win)
        return win

    yield _make

    for win in created:
        win.doc_manager.set_modified(False)
        win.editor.document().setModified(False)
        win.stop_webcam()
        win.close()
        win.deleteLater()
    qapp.processEvents()
