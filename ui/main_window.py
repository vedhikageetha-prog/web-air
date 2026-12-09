"""Main single-window AirType application coordinating editor, keyboard, emoji, files, and webcam."""

from __future__ import annotations

import platform
import subprocess
from pathlib import Path
from PySide6.QtCore import QEvent, QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QMouseEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizeGrip,
    QVBoxLayout,
    QWidget,
)

from core.autosave_manager import AutosaveManager
from core.document_manager import DocumentManager
from core.file_manager import FileManager, FileManagerError
from core.keyboard_controller import KeyboardController
from core.settings_manager import AppSettings, SettingsManager
from ui.editor import NotepadWorkspace
from ui.emoji_panel import EmojiPanel
from ui.settings_dialog import SettingsDialog
from ui.status_bar import AirTypeStatusBar
from ui.theme_manager import ThemePalette, build_stylesheet, resolve_palette
from ui.toolbar import MenuAndToolbar
from ui.top_bar import TopAppBar
from ui.virtual_keyboard import VirtualKeyboardWidget
from ui.webcam_preview import WebcamMiniPreview
from webcam.gesture_controller import GestureWorker


class AirTypeMainWindow(QMainWindow):
    """Primary desktop window assembling TopBar, Toolbar, Notepad, Keyboard, Emoji, and StatusBar."""

    RESIZE_MARGIN = 6

    def __init__(
        self,
        *,
        settings_manager: SettingsManager | None = None,
        autosave_manager: AutosaveManager | None = None,
        check_recovery_on_start: bool = True,
    ) -> None:
        super().__init__()
        self.setWindowTitle("AirType")
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMinimumSize(820, 580)

        self.settings_manager = settings_manager or SettingsManager()
        self.settings = self.settings_manager.load()
        self.doc_manager = DocumentManager()
        self.autosave_manager = autosave_manager or AutosaveManager()
        self.keyboard_controller = KeyboardController(shortcut_callback=self._on_virtual_shortcut)
        self.keyboard_controller.set_layout_mode(self.settings.keyboard_layout)

        self._palette: ThemePalette = resolve_palette(self.settings.theme)
        self._gesture_worker: GestureWorker | None = None
        self._webcam_enabled = False
        self._webcam_status_text = "Off"
        self._resize_edge: str | None = None
        self._resize_start_geom: QRect | None = None
        self._resize_start_pos: QPoint | None = None

        self.resize(self.settings.window_width, self.settings.window_height)
        self._build_ui()
        self._connect_signals()
        self._apply_all_settings(save=False)

        # Surface any invalid settings warnings unobtrusively
        if self.settings_manager.last_warnings:
            self.toolbar.show_toast(
                "Some invalid settings were reset to safe defaults.",
                kind="warning",
                duration_ms=4000,
            )

        # Periodic local draft autosave (never overwrites user's original document)
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setInterval(12000)
        self._autosave_timer.timeout.connect(self._save_recovery_draft)
        self._autosave_timer.start()

        if check_recovery_on_start:
            QTimer.singleShot(180, self._check_recovery_draft)

        self.editor.setFocus()

    def _build_ui(self) -> None:
        self.shell = QFrame()
        self.shell.setObjectName("AirTypeShell")
        self.shell.setProperty("maximized", "false")
        self.setCentralWidget(self.shell)

        shell_layout = QVBoxLayout(self.shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)

        # A. Top Application Bar
        self.top_bar = TopAppBar(self.shell)
        shell_layout.addWidget(self.top_bar)

        # B. Menu Bar + Document Toolbar
        self.toolbar = MenuAndToolbar(self.shell)
        shell_layout.addWidget(self.toolbar)

        # C. Main Notepad Workspace (Primary focus: 55-65%+ vertical share)
        self.workspace = NotepadWorkspace(self.shell)
        self.editor = self.workspace.editor
        self.find_bar = self.workspace.find_bar
        shell_layout.addWidget(self.workspace, 65)

        # On-demand Emoji Panel (hidden by default so it never steals permanent screen space)
        self.emoji_host = QWidget(self.shell)
        emoji_host_layout = QHBoxLayout(self.emoji_host)
        emoji_host_layout.setContentsMargins(14, 0, 14, 6)
        self.emoji_panel = EmojiPanel(self.emoji_host)
        self.emoji_panel.setMaximumWidth(520)
        emoji_host_layout.addStretch(1)
        emoji_host_layout.addWidget(self.emoji_panel, 4)
        emoji_host_layout.addStretch(1)
        self.emoji_host.setVisible(False)
        shell_layout.addWidget(self.emoji_host)

        # D. Compact Virtual Keyboard Section (+ optional small webcam preview side card)
        self.keyboard_section = QFrame(self.shell)
        self.keyboard_section.setObjectName("KeyboardSection")
        kb_row = QHBoxLayout(self.keyboard_section)
        kb_row.setContentsMargins(8, 2, 10, 4)
        kb_row.setSpacing(10)

        self.virtual_keyboard = VirtualKeyboardWidget(self.keyboard_controller, self.keyboard_section)
        self.webcam_preview = WebcamMiniPreview(self.keyboard_section)

        kb_row.addWidget(self.virtual_keyboard, 1)
        kb_row.addWidget(self.webcam_preview, 0, Qt.AlignmentFlag.AlignVCenter)
        shell_layout.addWidget(self.keyboard_section)

        # E. Minimal Bottom Status Bar + Size Grip
        bottom_strip = QHBoxLayout()
        bottom_strip.setContentsMargins(0, 0, 0, 0)
        bottom_strip.setSpacing(0)
        self.status_bar = AirTypeStatusBar(self.shell)
        self.size_grip = QSizeGrip(self.shell)
        self.size_grip.setFixedSize(14, 14)
        bottom_strip.addWidget(self.status_bar, 1)
        bottom_strip.addWidget(self.size_grip, 0, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)
        shell_layout.addLayout(bottom_strip)

        self.installEventFilter(self)

    def _connect_signals(self) -> None:
        # Top App Bar
        self.top_bar.theme_toggle_requested.connect(self.toggle_theme)
        self.top_bar.webcam_toggle_requested.connect(self.toggle_webcam)
        self.top_bar.settings_requested.connect(lambda: self.open_settings_dialog("appearance"))
        self.top_bar.minimize_requested.connect(self.showMinimized)
        self.top_bar.maximize_restore_requested.connect(self.toggle_maximize_restore)
        self.top_bar.close_requested.connect(self.close)

        # Menu & Toolbar
        self.toolbar.new_requested.connect(self.new_document)
        self.toolbar.open_requested.connect(self.open_document)
        self.toolbar.save_requested.connect(self.save_document)
        self.toolbar.save_as_requested.connect(self.save_document_as)
        self.toolbar.export_txt_requested.connect(self.export_as_txt)
        self.toolbar.reveal_explorer_requested.connect(self.reveal_in_file_explorer)
        self.toolbar.exit_requested.connect(self.close)

        self.toolbar.undo_requested.connect(self.editor.undo)
        self.toolbar.redo_requested.connect(self.editor.redo)
        self.toolbar.cut_requested.connect(self.editor.cut)
        self.toolbar.copy_requested.connect(self.editor.copy)
        self.toolbar.paste_requested.connect(self.editor.paste)
        self.toolbar.select_all_requested.connect(self.editor.selectAll)
        self.toolbar.find_requested.connect(lambda: self.find_bar.open_bar(show_replace=False))
        self.toolbar.replace_requested.connect(lambda: self.find_bar.open_bar(show_replace=True))

        self.toolbar.toggle_keyboard_requested.connect(self.toggle_virtual_keyboard)
        self.toolbar.toggle_emoji_requested.connect(self.toggle_emoji_panel)
        self.toolbar.toggle_webcam_requested.connect(self.toggle_webcam)
        self.toolbar.toggle_fullscreen_requested.connect(self.toggle_fullscreen)
        self.toolbar.zoom_in_requested.connect(self.zoom_in)
        self.toolbar.zoom_out_requested.connect(self.zoom_out)
        self.toolbar.font_family_changed.connect(self._on_toolbar_font_changed)

        self.toolbar.open_settings_tab_requested.connect(self.open_settings_dialog)
        self.toolbar.about_requested.connect(self.show_about_dialog)

        # Editor state
        self.editor.metrics_changed.connect(self.status_bar.update_metrics)
        self.editor.document().modificationChanged.connect(self._on_editor_modified_changed)
        self.editor.undoAvailable.connect(self._sync_undo_redo)
        self.editor.redoAvailable.connect(self._sync_undo_redo)

        # Virtual Keyboard & Emoji Panel
        self.virtual_keyboard.key_activated.connect(self.handle_virtual_key)
        self.emoji_panel.emoji_selected.connect(self.handle_emoji_selected)
        self.emoji_panel.closed.connect(self._on_emoji_panel_closed)

    # -- Theme & Settings --

    def _apply_all_settings(self, *, save: bool = True) -> None:
        self._palette = resolve_palette(self.settings.theme)
        self.setStyleSheet(build_stylesheet(self._palette))
        self.top_bar.apply_palette(self._palette)
        self.toolbar.apply_palette(self._palette)
        self.virtual_keyboard.cursor_overlay.set_colors(self._palette.accent, self._palette.success)
        self.emoji_panel.cursor_overlay.set_colors(self._palette.accent, self._palette.success)

        self.editor.apply_typography(
            self.settings.font_family,
            self.settings.font_size,
            self.settings.line_spacing,
            self.settings.word_wrap,
        )
        self.toolbar.sync_typography_controls(self.settings.font_family, self.settings.font_size)

        self.virtual_keyboard.set_key_size(self.settings.key_size)
        if self.keyboard_controller.layout_mode != self.settings.keyboard_layout:
            self.keyboard_controller.set_layout_mode(self.settings.keyboard_layout)
            self.virtual_keyboard.rebuild_layout()

        self.virtual_keyboard.setVisible(self.settings.keyboard_visible)
        self._update_keyboard_section_visibility()
        self.emoji_panel.set_history(self.settings.recent_emojis, self.settings.emoji_usage)

        if self._gesture_worker is not None:
            self._gesture_worker.update_tuning(
                tracking_sensitivity=self.settings.tracking_sensitivity,
                pinch_sensitivity=self.settings.pinch_sensitivity,
                debounce_ms=self.settings.gesture_debounce_ms,
                emit_preview=self.settings.webcam_preview_visible,
            )
            self.webcam_preview.setVisible(
                self._webcam_enabled and self.settings.webcam_preview_visible
            )

        self._sync_ui_Chrome()
        if save:
            ok, err = self.settings_manager.save(self.settings)
            if not ok and err:
                self.toolbar.show_toast(err, kind="error")

    def _sync_ui_Chrome(self) -> None:
        state = self.doc_manager.state
        self.top_bar.set_document_info(state.display_name, state.is_modified)
        self.top_bar.set_webcam_active(self._webcam_enabled)
        self.top_bar.set_maximized_state(self.isMaximized() or self.isFullScreen())

        save_status = "Unsaved" if state.is_modified else "Saved"
        self.status_bar.update_document_status(state.format_badge, save_status)
        self.status_bar.update_webcam_status(self._webcam_enabled, self._webcam_status_text)

        has_disk_file = state.file_path is not None and state.file_path.exists()
        self.toolbar.set_file_explorer_available(has_disk_file)
        self.toolbar.update_recent_files(
            self.settings.recent_files,
            self._open_recent_file,
            self._clear_recent_files,
        )

        self.toolbar.sync_view_checks(
            keyboard_visible=self.settings.keyboard_visible,
            emoji_visible=self.emoji_host.isVisible(),
            webcam_active=self._webcam_enabled,
            fullscreen=self.isFullScreen(),
        )

    def _update_keyboard_section_visibility(self) -> None:
        show_section = self.settings.keyboard_visible or (
            self._webcam_enabled and self.settings.webcam_preview_visible
        )
        self.keyboard_section.setVisible(show_section)

    def toggle_theme(self) -> None:
        """Toggle cleanly between Light and Dark theme."""
        self.settings.theme = "light" if self._palette.is_dark else "dark"
        self._apply_all_settings(save=True)

    def open_settings_dialog(self, tab_key: str = "appearance") -> None:
        """Open Settings modal directly on the requested tab."""
        dlg = SettingsDialog(self.settings, self)
        dlg.setStyleSheet(build_stylesheet(self._palette))
        dlg.open_tab(tab_key)
        dlg.settings_applied.connect(self._on_settings_applied)
        dlg.exec()

    def _on_settings_applied(self, updated: AppSettings) -> None:
        self.settings = updated
        self._apply_all_settings(save=True)

    def show_about_dialog(self) -> None:
        """Display clean About AirType information dialog."""
        QMessageBox.information(
            self,
            "About AirType",
            "<h3>AirType</h3>"
            "<p>Professional Virtual Keyboard &amp; Smart Notepad.</p>"
            "<p>Built with Python, PySide6, OpenCV, and MediaPipe.<br>"
            "Runs 100% locally with full Unicode and UTF-8 emoji support.</p>",
        )

    # -- Editor State & Virtual Input --

    def _on_editor_modified_changed(self, modified: bool) -> None:
        self.doc_manager.set_modified(modified)
        self._sync_ui_Chrome()

    def _sync_undo_redo(self, _avail: bool = False) -> None:
        doc = self.editor.document()
        self.toolbar.set_undo_redo_state(doc.isUndoAvailable(), doc.isRedoAvailable())

    def _on_toolbar_font_changed(self, font_family: str) -> None:
        if font_family and font_family != self.settings.font_family:
            self.settings.font_family = font_family
            self._apply_all_settings(save=True)
            self._ensure_editor_focused()

    def _ensure_editor_focused(self) -> None:
        """Keep active Notepad text cursor connected and visible across virtual/toolbar input."""
        if not self.find_bar.isVisible():
            self.editor.setFocus()
        self.editor.ensureCursorVisible()

    def handle_virtual_key(self, key_code: str) -> None:
        """Route virtual key press through KeyboardController without resetting text or cursor."""
        prev_layout = self.keyboard_controller.layout_mode
        prev_page = self.keyboard_controller.symbol_page

        outcome = self.keyboard_controller.process_key(key_code, self.editor)

        if outcome.toggle_emoji:
            self.toggle_emoji_panel()
            return

        if (
            self.keyboard_controller.layout_mode != prev_layout
            or self.keyboard_controller.symbol_page != prev_page
        ):
            self.settings.keyboard_layout = self.keyboard_controller.layout_mode
            self.virtual_keyboard.rebuild_layout()
        else:
            self.virtual_keyboard.refresh_modifier_visuals()
        self._ensure_editor_focused()

    def _on_virtual_shortcut(self, cmd: str) -> None:
        mapping = {
            "s": self.save_document,
            "f": lambda: self.find_bar.open_bar(show_replace=False),
            "h": lambda: self.find_bar.open_bar(show_replace=True),
            "n": self.new_document,
            "o": self.open_document,
        }
        fn = mapping.get(cmd)
        if fn is not None:
            fn()

    def toggle_virtual_keyboard(self) -> None:
        """Show or hide the virtual keyboard without disturbing editor text."""
        self.settings.keyboard_visible = not self.settings.keyboard_visible
        self.virtual_keyboard.setVisible(self.settings.keyboard_visible)
        self._update_keyboard_section_visibility()
        self._sync_ui_Chrome()
        self.settings_manager.save(self.settings)

    def toggle_emoji_panel(self) -> None:
        """Open or close the compact emoji panel while preserving exact cursor position."""
        saved_cursor = self.editor.textCursor()
        if self.emoji_host.isVisible():
            self.emoji_panel.hide_panel()
        else:
            self.emoji_panel.set_history(self.settings.recent_emojis, self.settings.emoji_usage)
            self.emoji_host.setVisible(True)
            self.emoji_panel.show_panel()
        self.editor.setTextCursor(saved_cursor)
        self.editor.setFocus()
        self._sync_ui_Chrome()

    def _on_emoji_panel_closed(self) -> None:
        self.emoji_host.setVisible(False)
        self.editor.setFocus()
        self._sync_ui_Chrome()

    def handle_emoji_selected(self, emoji: str) -> None:
        """Insert chosen emoji at current editor cursor and record recent/frequent history."""
        self.editor.insert_text(emoji)
        self.settings_manager.record_emoji_use(emoji)
        self.settings = self.settings_manager.settings
        self.emoji_panel.set_history(self.settings.recent_emojis, self.settings.emoji_usage)
        self.editor.setFocus()

    def zoom_in(self) -> None:
        """Increase editor font size up to 48 pt."""
        if self.settings.font_size < 48:
            self.settings.font_size += 1
            self._apply_all_settings(save=True)

    def zoom_out(self) -> None:
        """Decrease editor font size down to 8 pt."""
        if self.settings.font_size > 8:
            self.settings.font_size -= 1
            self._apply_all_settings(save=True)

    # -- File Management & Draft Recovery --

    def _confirm_discard_unsaved(self) -> bool:
        """Warn user before discarding unsaved edits; returns True if safe to proceed."""
        if not self.settings.confirm_discard or not self.doc_manager.state.is_modified:
            return True

        doc_name = self.doc_manager.state.display_name
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setWindowTitle("Unsaved Changes")
        msg.setText(f"Do you want to save changes to '{doc_name}'?")
        msg.setInformativeText("Your unsaved changes will be lost if you don't save them.")
        save_btn = msg.addButton("Save", QMessageBox.ButtonRole.AcceptRole)
        discard_btn = msg.addButton("Don't Save", QMessageBox.ButtonRole.DestructiveRole)
        cancel_btn = msg.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        msg.setDefaultButton(save_btn)
        msg.exec()

        clicked = msg.clickedButton()
        if clicked == save_btn:
            return self.save_document()
        if clicked == discard_btn:
            return True
        if clicked == cancel_btn:
            return False
        return False

    def new_document(self) -> bool:
        """Start a clean untitled document after confirming unsaved changes."""
        if not self._confirm_discard_unsaved():
            return False
        self.editor.set_document_text("")
        self.doc_manager.new_document()
        self.autosave_manager.clear_draft()
        self._sync_undo_redo()
        self._sync_ui_Chrome()
        self.editor.setFocus()
        return True

    def open_document(self, path_override: Path | str | None = None) -> bool:
        """Open a UTF-8 .txt document via native file picker (or explicit test path)."""
        if not self._confirm_discard_unsaved():
            return False

        if path_override is None:
            start_dir = self._dialog_start_dir()
            selected, _ = QFileDialog.getOpenFileName(
                self,
                "Open Text Document",
                start_dir,
                "Text Documents (*.txt);;All Files (*.*)",
            )
            if not selected:
                return False
            target = Path(selected)
        else:
            target = Path(path_override)

        try:
            result = FileManager.read_text_file(target)
        except FileManagerError as exc:
            QMessageBox.warning(self, "Cannot Open File", str(exc))
            return False

        self.editor.set_document_text(result.content)
        self.doc_manager.mark_opened(result.path)
        self.settings_manager.record_recent_file(result.path)
        self.settings = self.settings_manager.settings
        self.autosave_manager.clear_draft()
        self._sync_undo_redo()
        self._sync_ui_Chrome()
        self.toolbar.show_toast(f"Opened {result.path.name}", kind="info")
        self.editor.setFocus()
        return True

    def _open_recent_file(self, path: Path) -> None:
        self.open_document(path_override=path)

    def _clear_recent_files(self) -> None:
        self.settings.recent_files.clear()
        self.settings_manager.save(self.settings)
        self._sync_ui_Chrome()

    def reveal_in_file_explorer(self) -> None:
        """Open the active saved document's folder in Windows File Explorer."""
        target = self.doc_manager.state.file_path
        if target is None or not target.exists():
            QMessageBox.information(
                self,
                "Reveal in File Explorer",
                "Please save this document first to view it in File Explorer.",
            )
            return

        try:
            if platform.system() == "Windows":
                subprocess.Popen(["explorer", f"/select,{target}"])
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", "-R", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target.parent)])
        except OSError as exc:
            QMessageBox.warning(self, "File Explorer Error", f"Could not open File Explorer: {exc}")

    def save_document(self) -> bool:
        """Save active document to its current path or trigger Save As if untitled."""
        current_path = self.doc_manager.state.file_path
        if current_path is None:
            return self.save_document_as()
        return self._write_to_path(current_path, update_active_doc=True)

    def save_document_as(self, path_override: Path | str | None = None) -> bool:
        """Save active document to a user-selected path via native Save dialog."""
        if path_override is None:
            start_dir = self._dialog_start_dir()
            suggested = (
                str(Path(start_dir) / self.doc_manager.state.display_name)
                if start_dir
                else self.doc_manager.state.display_name
            )
            selected, _ = QFileDialog.getSaveFileName(
                self,
                "Save Document As",
                suggested,
                "Text Documents (*.txt)",
            )
            if not selected:
                return False
            target = FileManager.ensure_txt_extension(selected)
        else:
            target = FileManager.ensure_txt_extension(path_override)
            if target.exists():
                ans = QMessageBox.question(
                    self,
                    "Confirm Overwrite",
                    f"'{target.name}' already exists. Do you want to replace it?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if ans != QMessageBox.StandardButton.Yes:
                    return False

        return self._write_to_path(target, update_active_doc=True)

    def export_as_txt(self, path_override: Path | str | None = None) -> bool:
        """Export a UTF-8 .txt copy without changing the active document path."""
        if path_override is None:
            start_dir = self._dialog_start_dir()
            suggested = (
                str(Path(start_dir) / self.doc_manager.state.display_name)
                if start_dir
                else self.doc_manager.state.display_name
            )
            selected, _ = QFileDialog.getSaveFileName(
                self,
                "Export as TXT",
                suggested,
                "Text Documents (*.txt)",
            )
            if not selected:
                return False
            target = FileManager.ensure_txt_extension(selected)
        else:
            target = FileManager.ensure_txt_extension(path_override)

        return self._write_to_path(target, update_active_doc=False)

    def _write_to_path(self, target: Path, *, update_active_doc: bool) -> bool:
        text = self.editor.toPlainText()
        try:
            saved_path = FileManager.write_text_file(target, text, overwrite=True)
        except FileManagerError as exc:
            QMessageBox.warning(self, "Save Failed", str(exc))
            return False

        if update_active_doc:
            self.editor.document().setModified(False)
            self.doc_manager.mark_saved(saved_path)
            self.settings_manager.record_recent_file(saved_path)
            self.settings = self.settings_manager.settings
            self.autosave_manager.clear_draft()
            self._sync_ui_Chrome()
            self.toolbar.show_toast(f"Saved {saved_path.name}", kind="success")
        else:
            self.settings_manager.record_recent_file(saved_path)
            self.settings = self.settings_manager.settings
            self._sync_ui_Chrome()
            self.toolbar.show_toast(f"Exported {saved_path.name}", kind="success")
        return True

    def _dialog_start_dir(self) -> str:
        active = self.doc_manager.state.file_path
        if active is not None and active.parent.is_dir():
            return str(active.parent)
        cfg_dir = self.settings.default_save_dir
        if cfg_dir and Path(cfg_dir).is_dir():
            return cfg_dir
        last_dir = self.settings.last_used_dir
        if last_dir and Path(last_dir).is_dir():
            return last_dir
        return ""

    def _save_recovery_draft(self) -> None:
        if not self.settings.autosave_enabled:
            return
        if not self.doc_manager.state.is_modified:
            return
        self.autosave_manager.save_draft(
            text=self.editor.toPlainText(),
            file_path=self.doc_manager.state.file_path,
            cursor_position=self.editor.textCursor().position(),
        )

    def _check_recovery_draft(self) -> None:
        if not self.settings.autosave_enabled:
            return
        draft = self.autosave_manager.load_draft()
        if draft is None:
            return

        ans = QMessageBox.question(
            self,
            "Recover Unsaved Draft",
            "AirType found an unsaved draft from your previous session.\n"
            "Would you like to restore it? (Your original file has not been modified.)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.editor.set_document_text(draft.text)
            if draft.file_path:
                self.doc_manager.state.file_path = Path(draft.file_path)
            self.editor.document().setModified(True)
            self.doc_manager.set_modified(True)
            cursor = self.editor.textCursor()
            cursor.setPosition(min(draft.cursor_position, len(draft.text)))
            self.editor.setTextCursor(cursor)
            self._sync_ui_Chrome()
            self.toolbar.show_toast("Recovered unsaved draft", kind="info")
        else:
            self.autosave_manager.clear_draft()

    # -- Optional Webcam Hand Gesture Input --

    def _request_camera_permission(self) -> bool:
        """Ask user explicitly before enabling camera capture if not previously remembered."""
        if self.settings.camera_permission_granted:
            return True

        dlg = QDialog(self)
        dlg.setWindowTitle("Camera Permission")
        dlg.setStyleSheet(build_stylesheet(self._palette))
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        msg = QLabel(
            "AirType would like to access your webcam for local fingertip gesture typing.\n"
            "Video frames are processed solely on your device and are never saved or uploaded."
        )
        msg.setWordWrap(True)
        remember = QCheckBox("Remember my permission choice")
        remember.setChecked(True)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setProperty("class", "CompactActionBtn")
        allow_btn = QPushButton("Allow Camera")
        allow_btn.setProperty("class", "CompactActionBtn")
        cancel_btn.clicked.connect(dlg.reject)
        allow_btn.clicked.connect(dlg.accept)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(allow_btn)

        layout.addWidget(msg)
        layout.addWidget(remember)
        layout.addLayout(btn_row)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return False

        if remember.isChecked():
            self.settings.camera_permission_granted = True
            self.settings_manager.save(self.settings)
        return True

    def toggle_webcam(self) -> None:
        """Enable or disable optional webcam gesture input."""
        if self._webcam_enabled:
            self.stop_webcam()
        else:
            self.start_webcam()

    def start_webcam(self, *, skip_permission_prompt: bool = False) -> bool:
        """Start the dedicated background webcam gesture thread."""
        if self._webcam_enabled:
            return True
        if not skip_permission_prompt and not self._request_camera_permission():
            self._sync_ui_Chrome()
            return False

        worker = GestureWorker(
            camera_index=self.settings.camera_index,
            tracking_sensitivity=self.settings.tracking_sensitivity,
            pinch_sensitivity=self.settings.pinch_sensitivity,
            debounce_ms=self.settings.gesture_debounce_ms,
            emit_preview=self.settings.webcam_preview_visible,
            parent=self,
        )
        worker.tracking_updated.connect(self._on_gesture_tracking_updated)
        worker.pinch_triggered.connect(self._on_gesture_pinch_triggered)
        worker.preview_frame_ready.connect(self.webcam_preview.update_frame)
        worker.status_changed.connect(self._on_webcam_status_changed)
        worker.error_occurred.connect(self._on_webcam_error)

        self._gesture_worker = worker
        self._webcam_enabled = True
        self._webcam_status_text = "Starting..."
        self.webcam_preview.setVisible(self.settings.webcam_preview_visible)
        self._update_keyboard_section_visibility()
        self._sync_ui_Chrome()
        worker.start()
        return True

    def stop_webcam(self) -> None:
        """Stop webcam worker thread and release hardware immediately."""
        if self._gesture_worker is not None:
            self._gesture_worker.stop_worker()
            self._gesture_worker.deleteLater()
            self._gesture_worker = None

        self._webcam_enabled = False
        self._webcam_status_text = "Off"
        self.virtual_keyboard.clear_gesture_hover()
        self.emoji_panel.clear_gesture_hover()
        self.webcam_preview.reset_view()
        self.webcam_preview.setVisible(False)
        self._update_keyboard_section_visibility()
        self._sync_ui_Chrome()

    def _on_webcam_status_changed(self, status_text: str) -> None:
        self._webcam_status_text = status_text
        self.webcam_preview.update_tracking_state(status_text, is_pinched=False)
        self.status_bar.update_webcam_status(self._webcam_enabled, status_text)

    def _on_webcam_error(self, message: str) -> None:
        self.stop_webcam()
        self.toolbar.show_toast("Webcam unavailable", kind="error", duration_ms=3500)
        QMessageBox.warning(self, "Webcam Error", message)

    def _on_gesture_tracking_updated(
        self,
        norm_x: float,
        norm_y: float,
        pinch_progress: float,
        is_pinched: bool,
        hand_detected: bool,
    ) -> None:
        if not self._webcam_enabled or not self.settings.gesture_input_enabled:
            self.virtual_keyboard.clear_gesture_hover()
            self.emoji_panel.clear_gesture_hover()
            return

        if not hand_detected:
            self.virtual_keyboard.clear_gesture_hover()
            self.emoji_panel.clear_gesture_hover()
            self.webcam_preview.update_tracking_state("No hand", is_pinched=False, aim_label="")
            return

        aim_label = ""
        if self.emoji_host.isVisible():
            self.virtual_keyboard.clear_gesture_hover()
            hit = self.emoji_panel.update_gesture_hover(norm_x, norm_y)
            self.emoji_panel.cursor_overlay.update_pointer(
                visible=True,
                norm_x=norm_x,
                norm_y=norm_y,
                pinch_progress=pinch_progress,
                is_pinched=is_pinched,
            )
            if hit is not None:
                aim_label = hit.text()
        elif self.virtual_keyboard.isVisible():
            self.emoji_panel.clear_gesture_hover()
            self.virtual_keyboard.update_gesture_hover(norm_x, norm_y)
            self.virtual_keyboard.cursor_overlay.update_pointer(
                visible=True,
                norm_x=norm_x,
                norm_y=norm_y,
                pinch_progress=pinch_progress,
                is_pinched=is_pinched,
            )
            aim_label = self.virtual_keyboard.hovered_key_display()

        self.webcam_preview.update_tracking_state(
            "Tracking",
            is_pinched=is_pinched,
            aim_label=aim_label,
        )

    def _on_gesture_pinch_triggered(self, norm_x: float, norm_y: float) -> None:
        if not self._webcam_enabled or not self.settings.gesture_input_enabled:
            return
        if self.emoji_host.isVisible():
            self.emoji_panel.update_gesture_hover(norm_x, norm_y)
            self.emoji_panel.activate_gesture_hovered()
        elif self.virtual_keyboard.isVisible():
            self.virtual_keyboard.update_gesture_hover(norm_x, norm_y)
            self.virtual_keyboard.activate_gesture_hovered()

    # -- Window State, Resize & Shutdown --

    def toggle_maximize_restore(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        elif self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self._update_shell_maximized_style()
        self._sync_ui_Chrome()

    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
        self._update_shell_maximized_style()
        self._sync_ui_Chrome()

    def _update_shell_maximized_style(self) -> None:
        is_max = self.isMaximized() or self.isFullScreen()
        self.shell.setProperty("maximized", "true" if is_max else "false")
        self.shell.style().unpolish(self.shell)
        self.shell.style().polish(self.shell)
        self.size_grip.setVisible(not is_max)

    def _hit_test_resize_edge(self, pos: QPoint) -> str | None:
        if self.isMaximized() or self.isFullScreen():
            return None
        m = self.RESIZE_MARGIN
        w, h = self.width(), self.height()
        left = pos.x() <= m
        right = pos.x() >= w - m
        top = pos.y() <= m
        bottom = pos.y() >= h - m

        if top and left:
            return "tl"
        if top and right:
            return "tr"
        if bottom and left:
            return "bl"
        if bottom and right:
            return "br"
        if left:
            return "l"
        if right:
            return "r"
        if top:
            return "t"
        if bottom:
            return "b"
        return None

    def eventFilter(self, watched, event) -> bool:  # type: ignore[override]
        if watched is self and isinstance(event, QMouseEvent):
            if event.type() == QEvent.Type.MouseMove and self._resize_edge is None:
                edge = self._hit_test_resize_edge(event.position().toPoint())
                cursor_map = {
                    "l": Qt.CursorShape.SizeHorCursor,
                    "r": Qt.CursorShape.SizeHorCursor,
                    "t": Qt.CursorShape.SizeVerCursor,
                    "b": Qt.CursorShape.SizeVerCursor,
                    "tl": Qt.CursorShape.SizeFDiagCursor,
                    "br": Qt.CursorShape.SizeFDiagCursor,
                    "tr": Qt.CursorShape.SizeBDiagCursor,
                    "bl": Qt.CursorShape.SizeBDiagCursor,
                }
                if edge in cursor_map:
                    self.setCursor(cursor_map[edge])
                else:
                    self.unsetCursor()
            elif event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                edge = self._hit_test_resize_edge(event.position().toPoint())
                if edge is not None:
                    self._resize_edge = edge
                    self._resize_start_geom = self.geometry()
                    self._resize_start_pos = event.globalPosition().toPoint()
                    return True
            elif event.type() == QEvent.Type.MouseMove and self._resize_edge is not None:
                self._perform_edge_resize(event.globalPosition().toPoint())
                return True
            elif event.type() == QEvent.Type.MouseButtonRelease and self._resize_edge is not None:
                self._resize_edge = None
                self._resize_start_geom = None
                self._resize_start_pos = None
                return True
        return super().eventFilter(watched, event)

    def _perform_edge_resize(self, global_pos: QPoint) -> None:
        if not self._resize_geom_valid():
            return
        assert self._resize_start_geom is not None and self._resize_start_pos is not None
        dx = global_pos.x() - self._resize_start_pos.x()
        dy = global_pos.y() - self._resize_start_pos.y()
        geom = QRect(self._resize_start_geom)
        min_w, min_h = self.minimumWidth(), self.minimumHeight()
        edge = self._resize_edge or ""

        if "r" in edge:
            geom.setRight(max(geom.left() + min_w, geom.right() + dx))
        if "b" in edge:
            geom.setBottom(max(geom.top() + min_h, geom.bottom() + dy))
        if "l" in edge:
            new_left = min(geom.right() - min_w, geom.left() + dx)
            geom.setLeft(new_left)
        if "t" in edge:
            new_top = min(geom.bottom() - min_h, geom.top() + dy)
            geom.setTop(new_top)
        self.setGeometry(geom)

    def _resize_geom_valid(self) -> bool:
        return self._resize_start_geom is not None and self._resize_start_pos is not None

    def closeEvent(self, event: QCloseEvent) -> None:
        """Check unsaved changes, persist window state, and cleanly stop webcam resources."""
        if not self._confirm_discard_unsaved():
            event.ignore()
            return

        self._autosave_timer.stop()
        self.stop_webcam()
        if not self.isMaximized() and not self.isFullScreen():
            self.settings.window_width = self.width()
            self.settings.window_height = self.height()
        self.settings_manager.save(self.settings)
        self.autosave_manager.clear_draft()
        event.accept()
