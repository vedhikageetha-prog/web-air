"""Menu bar and compact document toolbar with File Explorer saving and typography controls."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAction, QFontDatabase, QKeySequence
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMenuBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.icons import render_svg_icon
from ui.theme_manager import ThemePalette


CURATED_FONTS = (
    "Segoe UI Variable",
    "Segoe UI",
    "Consolas",
    "Calibri",
    "Georgia",
    "Verdana",
    "Arial",
)


class MenuAndToolbar(QWidget):
    """Combines File/Edit/View/Settings menu bar with document, File Explorer, and font controls."""

    new_requested = Signal()
    open_requested = Signal()
    save_requested = Signal()
    save_as_requested = Signal()
    export_txt_requested = Signal()
    reveal_explorer_requested = Signal()
    exit_requested = Signal()

    undo_requested = Signal()
    redo_requested = Signal()
    cut_requested = Signal()
    copy_requested = Signal()
    paste_requested = Signal()
    select_all_requested = Signal()
    find_requested = Signal()
    replace_requested = Signal()

    toggle_keyboard_requested = Signal()
    toggle_emoji_requested = Signal()
    toggle_webcam_requested = Signal()
    toggle_fullscreen_requested = Signal()
    zoom_in_requested = Signal()
    zoom_out_requested = Signal()

    font_family_changed = Signal(str)
    open_settings_tab_requested = Signal(str)
    about_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("MenuToolbarBar")
        self._palette: ThemePalette | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 2, 10, 4)
        root.setSpacing(2)

        # Row 1: Menu Bar
        self.menu_bar = QMenuBar(self)
        self.menu_bar.setNativeMenuBar(False)
        self._build_menus()
        root.addWidget(self.menu_bar)

        # Row 2: Compact Document Toolbar
        toolbar_row = QHBoxLayout()
        toolbar_row.setContentsMargins(6, 1, 4, 2)
        toolbar_row.setSpacing(4)

        self.btn_new = self._make_tb_btn("New", "New Document (Ctrl+N)", self.new_requested)
        self.btn_open = self._make_tb_btn("Open", "Open from File Explorer (Ctrl+O)", self.open_requested)
        self.btn_save = self._make_tb_btn("Save", "Save Document (Ctrl+S)", self.save_requested)
        self.btn_save_as = self._make_tb_btn(
            "Save As", "Save As via File Explorer (Ctrl+Shift+S)", self.save_as_requested
        )
        self.btn_explorer = self._make_tb_btn(
            "Explorer", "Reveal Saved File in File Explorer", self.reveal_explorer_requested
        )
        self.btn_explorer.setEnabled(False)

        self.btn_undo = self._make_tb_btn("Undo", "Undo (Ctrl+Z)", self.undo_requested)
        self.btn_redo = self._make_tb_btn("Redo", "Redo (Ctrl+Y)", self.redo_requested)
        self.btn_find = self._make_tb_btn("Find", "Find & Replace (Ctrl+F)", self.find_requested)

        self.btn_undo.setEnabled(False)
        self.btn_redo.setEnabled(False)

        toolbar_row.addWidget(self.btn_new)
        toolbar_row.addWidget(self.btn_open)
        toolbar_row.addWidget(self.btn_save)
        toolbar_row.addWidget(self.btn_save_as)
        toolbar_row.addWidget(self.btn_explorer)
        toolbar_row.addWidget(self._make_divider())
        toolbar_row.addWidget(self.btn_undo)
        toolbar_row.addWidget(self.btn_redo)
        toolbar_row.addWidget(self._make_divider())
        toolbar_row.addWidget(self.btn_find)

        toolbar_row.addStretch(1)

        # Inline non-blocking feedback toast
        self.toast_label = QLabel("")
        self.toast_label.setStyleSheet("font-size: 11px; padding: 2px 8px;")
        self.toast_label.setVisible(False)
        toolbar_row.addWidget(self.toast_label)

        # Compact Quick Typography Controls
        self.font_combo = QComboBox()
        self.font_combo.setProperty("class", "FontPickerCombo")
        self.font_combo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.font_combo.setToolTip("Editor Font Family")
        self._populate_font_combo()
        self.font_combo.currentTextChanged.connect(self.font_family_changed.emit)

        self.btn_size_down = self._make_tb_btn("A-", "Decrease Font Size (Ctrl+-)", self.zoom_out_requested)
        self.size_label = QLabel("13 pt")
        self.size_label.setStyleSheet("font-size: 11px; min-width: 34px; text-align: center;")
        self.size_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.btn_size_up = self._make_tb_btn("A+", "Increase Font Size (Ctrl+=)", self.zoom_in_requested)

        toolbar_row.addWidget(self.font_combo)
        toolbar_row.addWidget(self.btn_size_down)
        toolbar_row.addWidget(self.size_label)
        toolbar_row.addWidget(self.btn_size_up)

        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self._hide_toast)

        root.addLayout(toolbar_row)

    def _populate_font_combo(self) -> None:
        installed = set(QFontDatabase.families())
        candidates = [fam for fam in CURATED_FONTS if fam in installed]
        if not candidates:
            candidates = list(CURATED_FONTS[:5])
        for fam in candidates:
            self.font_combo.addItem(fam)

    def sync_typography_controls(self, font_family: str, font_size: int) -> None:
        """Keep toolbar font dropdown and size indicator aligned with active editor settings."""
        self.font_combo.blockSignals(True)
        idx = self.font_combo.findText(font_family)
        if idx < 0:
            self.font_combo.addItem(font_family)
            idx = self.font_combo.findText(font_family)
        self.font_combo.setCurrentIndex(max(0, idx))
        self.font_combo.blockSignals(False)
        self.size_label.setText(f"{font_size} pt")

    def _make_tb_btn(self, text: str, tooltip: str, signal: Signal) -> QPushButton:
        btn = QPushButton(text)
        btn.setProperty("class", "ToolbarBtn")
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setToolTip(tooltip)
        btn.clicked.connect(signal.emit)
        return btn

    def _make_divider(self) -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.Shape.VLine)
        line.setFixedHeight(16)
        line.setStyleSheet("color: rgba(128, 136, 150, 0.35); margin: 0 4px;")
        return line

    def _build_menus(self) -> None:
        # FILE
        file_menu = self.menu_bar.addMenu("File")
        self.act_new = self._add_action(file_menu, "New Document", "Ctrl+N", self.new_requested)
        self.act_open = self._add_action(file_menu, "Open...", "Ctrl+O", self.open_requested)
        self.recent_menu = QMenu("Open Recent", self)
        file_menu.addMenu(self.recent_menu)
        file_menu.addSeparator()
        self.act_save = self._add_action(file_menu, "Save", "Ctrl+S", self.save_requested)
        self.act_save_as = self._add_action(file_menu, "Save As...", "Ctrl+Shift+S", self.save_as_requested)
        self.act_export = self._add_action(file_menu, "Export as TXT...", "Ctrl+E", self.export_txt_requested)
        self.act_reveal_explorer = self._add_action(
            file_menu, "Reveal in File Explorer", "", self.reveal_explorer_requested
        )
        self.act_reveal_explorer.setEnabled(False)
        file_menu.addSeparator()
        self.act_exit = self._add_action(file_menu, "Exit", "Ctrl+Q", self.exit_requested)

        # EDIT
        edit_menu = self.menu_bar.addMenu("Edit")
        self.act_undo = self._add_action(edit_menu, "Undo", "Ctrl+Z", self.undo_requested)
        self.act_redo = self._add_action(edit_menu, "Redo", "Ctrl+Y", self.redo_requested)
        edit_menu.addSeparator()
        self.act_cut = self._add_action(edit_menu, "Cut", "Ctrl+X", self.cut_requested)
        self.act_copy = self._add_action(edit_menu, "Copy", "Ctrl+C", self.copy_requested)
        self.act_paste = self._add_action(edit_menu, "Paste", "Ctrl+V", self.paste_requested)
        self.act_select_all = self._add_action(edit_menu, "Select All", "Ctrl+A", self.select_all_requested)
        edit_menu.addSeparator()
        self.act_find = self._add_action(edit_menu, "Find", "Ctrl+F", self.find_requested)
        self.act_replace = self._add_action(edit_menu, "Replace", "Ctrl+H", self.replace_requested)

        # VIEW
        view_menu = self.menu_bar.addMenu("View")
        self.act_toggle_kb = self._add_action(
            view_menu, "Show Virtual Keyboard", "Ctrl+K", self.toggle_keyboard_requested, checkable=True
        )
        self.act_toggle_emoji = self._add_action(
            view_menu, "Show Emoji Panel", "Ctrl+J", self.toggle_emoji_requested, checkable=True
        )
        self.act_toggle_webcam = self._add_action(
            view_menu, "Enable Webcam Gestures", "Ctrl+Shift+W", self.toggle_webcam_requested, checkable=True
        )
        view_menu.addSeparator()
        self.act_fullscreen = self._add_action(
            view_menu, "Toggle Full Screen", "F11", self.toggle_fullscreen_requested, checkable=True
        )
        view_menu.addSeparator()
        self.act_zoom_in = self._add_action(view_menu, "Zoom In", "Ctrl+=", self.zoom_in_requested)
        self.act_zoom_in.setShortcuts([QKeySequence("Ctrl+="), QKeySequence("Ctrl++")])
        self.act_zoom_out = self._add_action(view_menu, "Zoom Out", "Ctrl+-", self.zoom_out_requested)

        # SETTINGS
        settings_menu = self.menu_bar.addMenu("Settings")
        act_app = QAction("Appearance...", self)
        act_app.triggered.connect(lambda: self.open_settings_tab_requested.emit("appearance"))
        settings_menu.addAction(act_app)

        act_kb = QAction("Keyboard Settings...", self)
        act_kb.triggered.connect(lambda: self.open_settings_tab_requested.emit("keyboard"))
        settings_menu.addAction(act_kb)

        act_cam = QAction("Webcam Settings...", self)
        act_cam.triggered.connect(lambda: self.open_settings_tab_requested.emit("webcam"))
        settings_menu.addAction(act_cam)

        act_gest = QAction("Gesture Sensitivity...", self)
        act_gest.triggered.connect(lambda: self.open_settings_tab_requested.emit("gestures"))
        settings_menu.addAction(act_gest)

        settings_menu.addSeparator()
        act_about = QAction("About AirType", self)
        act_about.triggered.connect(self.about_requested.emit)
        settings_menu.addAction(act_about)

    def _add_action(
        self,
        menu,
        text: str,
        shortcut: str,
        signal: Signal,
        *,
        checkable: bool = False,
    ) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.setCheckable(checkable)
        action.triggered.connect(signal.emit)
        menu.addAction(action)
        return action

    def update_recent_files(
        self,
        paths: list[str],
        open_callback: Callable[[Path], None],
        clear_callback: Callable[[], None],
    ) -> None:
        """Populate File -> Open Recent submenu with files explicitly opened or saved by the user."""
        self.recent_menu.clear()
        if not paths:
            empty_act = QAction("(No recent files)", self)
            empty_act.setEnabled(False)
            self.recent_menu.addAction(empty_act)
            return

        for p_str in paths:
            p = Path(p_str)
            act = QAction(f"{p.name}  —  {p.parent}", self)
            act.setToolTip(p_str)
            act.triggered.connect(lambda _checked=False, target=p: open_callback(target))
            self.recent_menu.addAction(act)

        self.recent_menu.addSeparator()
        clear_act = QAction("Clear Recent Files", self)
        clear_act.triggered.connect(clear_callback)
        self.recent_menu.addAction(clear_act)

    def set_file_explorer_available(self, available: bool) -> None:
        """Enable Reveal in File Explorer when active document exists on disk."""
        self.btn_explorer.setEnabled(available)
        self.act_reveal_explorer.setEnabled(available)

    def set_undo_redo_state(self, can_undo: bool, can_redo: bool) -> None:
        """Enable/disable Undo and Redo actions and buttons cleanly."""
        self.btn_undo.setEnabled(can_undo)
        self.btn_redo.setEnabled(can_redo)
        self.act_undo.setEnabled(can_undo)
        self.act_redo.setEnabled(can_redo)

    def sync_view_checks(
        self,
        *,
        keyboard_visible: bool,
        emoji_visible: bool,
        webcam_active: bool,
        fullscreen: bool,
    ) -> None:
        """Keep View menu checkmarks aligned with live application state."""
        self.act_toggle_kb.setChecked(keyboard_visible)
        self.act_toggle_emoji.setChecked(emoji_visible)
        self.act_toggle_webcam.setChecked(webcam_active)
        self.act_fullscreen.setChecked(fullscreen)

    def show_toast(self, message: str, *, kind: str = "info", duration_ms: int = 2600) -> None:
        """Display a subtle non-blocking feedback message in the toolbar."""
        color = "#16A34A"
        if self._palette is not None:
            if kind == "error":
                color = self._palette.danger
            elif kind == "warning":
                color = self._palette.warning
            elif kind == "success":
                color = self._palette.success
            else:
                color = self._palette.text_secondary
        self.toast_label.setStyleSheet(f"font-size: 11px; font-weight: 500; color: {color}; padding: 2px 8px;")
        self.toast_label.setText(message)
        self.toast_label.setVisible(True)
        self._toast_timer.start(duration_ms)

    def _hide_toast(self) -> None:
        self.toast_label.setVisible(False)

    def apply_palette(self, palette: ThemePalette) -> None:
        """Apply themed icons to toolbar buttons."""
        self._palette = palette
        c = palette.text_secondary
        self.btn_new.setIcon(render_svg_icon("new", c, 15))
        self.btn_open.setIcon(render_svg_icon("open", c, 15))
        self.btn_save.setIcon(render_svg_icon("save", c, 15))
        self.btn_save_as.setIcon(render_svg_icon("save_as", c, 15))
        self.btn_explorer.setIcon(render_svg_icon("explorer", c, 15))
        self.btn_undo.setIcon(render_svg_icon("undo", c, 15))
        self.btn_redo.setIcon(render_svg_icon("redo", c, 15))
        self.btn_find.setIcon(render_svg_icon("find", c, 15))
