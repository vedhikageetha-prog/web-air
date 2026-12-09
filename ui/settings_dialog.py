"""Tabbed Settings dialog for Appearance, Editor, Keyboard, Webcam & Gestures, and Storage."""

from __future__ import annotations

from dataclasses import replace
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFontComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.settings_manager import AppSettings
from webcam.camera_manager import CameraManager


class SettingsDialog(QDialog):
    """Compact settings dialog applying changes cleanly with live persistence."""

    settings_applied = Signal(AppSettings)

    TAB_MAP = {
        "appearance": 0,
        "editor": 0,
        "keyboard": 1,
        "webcam": 2,
        "gestures": 2,
        "storage": 3,
    }

    def __init__(self, current_settings: AppSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("AirType Settings")
        self.setMinimumSize(500, 420)
        self.resize(520, 450)
        self._draft = replace(current_settings)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(12)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_appearance_editor_tab(), "Appearance & Editor")
        self.tabs.addTab(self._build_keyboard_tab(), "Keyboard")
        self.tabs.addTab(self._build_webcam_tab(), "Webcam & Gestures")
        self.tabs.addTab(self._build_storage_tab(), "Storage")
        root.addWidget(self.tabs, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Apply
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_ok)
        buttons.rejected.connect(self.reject)
        apply_btn = buttons.button(QDialogButtonBox.StandardButton.Apply)
        if apply_btn is not None:
            apply_btn.clicked.connect(self._on_apply)

        root.addWidget(buttons)
        self._load_into_controls(self._draft)

    def open_tab(self, tab_key: str) -> None:
        """Select the tab matching a Settings menu item."""
        idx = self.TAB_MAP.get(tab_key, 0)
        self.tabs.setCurrentIndex(idx)

    def _build_appearance_editor_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        form.setContentsMargins(14, 14, 14, 14)
        form.setSpacing(10)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("System Default", "system")
        self.theme_combo.addItem("Light", "light")
        self.theme_combo.addItem("Dark", "dark")

        self.font_combo = QFontComboBox()
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(8, 48)
        self.font_size_spin.setSuffix(" pt")

        self.line_spacing_spin = QDoubleSpinBox()
        self.line_spacing_spin.setRange(1.0, 2.5)
        self.line_spacing_spin.setSingleStep(0.05)
        self.line_spacing_spin.setSuffix(" ×")

        self.word_wrap_check = QCheckBox("Wrap long lines inside editor")

        form.addRow("Theme:", self.theme_combo)
        form.addRow("Editor Font:", self.font_combo)
        form.addRow("Font Size:", self.font_size_spin)
        form.addRow("Line Spacing:", self.line_spacing_spin)
        form.addRow("Word Wrapping:", self.word_wrap_check)
        return page

    def _build_keyboard_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        form.setContentsMargins(14, 14, 14, 14)
        form.setSpacing(10)

        self.kb_visible_check = QCheckBox("Show on-screen virtual keyboard")

        self.key_size_combo = QComboBox()
        self.key_size_combo.addItem("Small", "small")
        self.key_size_combo.addItem("Medium (Recommended)", "medium")
        self.key_size_combo.addItem("Large", "large")

        self.kb_layout_combo = QComboBox()
        self.kb_layout_combo.addItem("Alphabet (QWERTY)", "alpha")
        self.kb_layout_combo.addItem("Numbers & Symbols", "symbols")

        self.gesture_input_check = QCheckBox("Allow webcam pinch gestures to type on virtual keys")

        form.addRow("Visibility:", self.kb_visible_check)
        form.addRow("Key Size:", self.key_size_combo)
        form.addRow("Default Layout:", self.kb_layout_combo)
        form.addRow("Gesture Typing:", self.gesture_input_check)
        return page

    def _build_webcam_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        form.setContentsMargins(14, 14, 14, 14)
        form.setSpacing(10)

        cam_row = QHBoxLayout()
        self.camera_combo = QComboBox()
        self.camera_combo.addItem("Camera 0 (Default)", 0)
        self.camera_combo.addItem("Camera 1", 1)
        self.camera_combo.addItem("Camera 2", 2)
        refresh_btn = QPushButton("Scan")
        refresh_btn.setProperty("class", "CompactActionBtn")
        refresh_btn.clicked.connect(self._scan_cameras)
        cam_row.addWidget(self.camera_combo, 1)
        cam_row.addWidget(refresh_btn)

        # Tracking sensitivity
        track_row = QHBoxLayout()
        self.track_slider = QSlider(Qt.Orientation.Horizontal)
        self.track_slider.setRange(10, 100)
        self.track_val_lbl = QLabel("55%")
        self.track_slider.valueChanged.connect(lambda v: self.track_val_lbl.setText(f"{v}%"))
        track_row.addWidget(self.track_slider, 1)
        track_row.addWidget(self.track_val_lbl)

        # Pinch sensitivity
        pinch_row = QHBoxLayout()
        self.pinch_slider = QSlider(Qt.Orientation.Horizontal)
        self.pinch_slider.setRange(10, 100)
        self.pinch_val_lbl = QLabel("55%")
        self.pinch_slider.valueChanged.connect(lambda v: self.pinch_val_lbl.setText(f"{v}%"))
        pinch_row.addWidget(self.pinch_slider, 1)
        pinch_row.addWidget(self.pinch_val_lbl)

        self.debounce_spin = QSpinBox()
        self.debounce_spin.setRange(100, 1200)
        self.debounce_spin.setSingleStep(25)
        self.debounce_spin.setSuffix(" ms")

        self.preview_visible_check = QCheckBox("Show compact webcam preview when active")

        form.addRow("Camera Device:", cam_row)
        form.addRow("Tracking Sensitivity:", track_row)
        form.addRow("Pinch Sensitivity:", pinch_row)
        form.addRow("Gesture Debounce:", self.debounce_spin)
        form.addRow("Preview:", self.preview_visible_check)
        return page

    def _build_storage_tab(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        form.setContentsMargins(14, 14, 14, 14)
        form.setSpacing(10)

        self.autosave_check = QCheckBox("Enable automatic local draft recovery")
        self.confirm_discard_check = QCheckBox("Ask before discarding unsaved changes")

        dir_row = QHBoxLayout()
        self.save_dir_input = QLineEdit()
        self.save_dir_input.setProperty("class", "CompactInput")
        self.save_dir_input.setPlaceholderText("Not set (use system dialog location)")
        self.save_dir_input.setReadOnly(True)

        browse_btn = QPushButton("Browse...")
        browse_btn.setProperty("class", "CompactActionBtn")
        browse_btn.clicked.connect(self._browse_save_dir)

        clear_btn = QPushButton("Clear")
        clear_btn.setProperty("class", "CompactActionBtn")
        clear_btn.clicked.connect(lambda: self.save_dir_input.clear())

        dir_row.addWidget(self.save_dir_input, 1)
        dir_row.addWidget(browse_btn)
        dir_row.addWidget(clear_btn)

        form.addRow("Draft Recovery:", self.autosave_check)
        form.addRow("Safety Prompt:", self.confirm_discard_check)
        form.addRow("Default Save Folder:", dir_row)

        note = QLabel(
            "Recovery drafts are stored privately in local app data and never overwrite your original files."
        )
        note.setWordWrap(True)
        note.setStyleSheet("font-size: 11px; color: #7B8494; padding-top: 6px;")
        form.addRow(note)
        return page

    def _scan_cameras(self) -> None:
        selected = self.camera_combo.currentData()
        cameras = CameraManager.list_available_cameras(max_index=4)
        self.camera_combo.clear()
        for idx, name in cameras:
            self.camera_combo.addItem(name, idx)
        pos = self.camera_combo.findData(selected)
        if pos >= 0:
            self.camera_combo.setCurrentIndex(pos)

    def _browse_save_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Choose Default Save Folder")
        if chosen:
            self.save_dir_input.setText(chosen)

    def _load_into_controls(self, s: AppSettings) -> None:
        self._set_combo_by_data(self.theme_combo, s.theme)
        self.font_combo.setCurrentFont(QFont(s.font_family))
        self.font_size_spin.setValue(s.font_size)
        self.line_spacing_spin.setValue(s.line_spacing)
        self.word_wrap_check.setChecked(s.word_wrap)

        self.kb_visible_check.setChecked(s.keyboard_visible)
        self._set_combo_by_data(self.key_size_combo, s.key_size)
        self._set_combo_by_data(self.kb_layout_combo, s.keyboard_layout)
        self.gesture_input_check.setChecked(s.gesture_input_enabled)

        pos = self.camera_combo.findData(s.camera_index)
        if pos < 0:
            self.camera_combo.addItem(f"Camera {s.camera_index}", s.camera_index)
            pos = self.camera_combo.findData(s.camera_index)
        self.camera_combo.setCurrentIndex(max(0, pos))

        self.track_slider.setValue(int(round(s.tracking_sensitivity * 100)))
        self.pinch_slider.setValue(int(round(s.pinch_sensitivity * 100)))
        self.debounce_spin.setValue(s.gesture_debounce_ms)
        self.preview_visible_check.setChecked(s.webcam_preview_visible)

        self.autosave_check.setChecked(s.autosave_enabled)
        self.confirm_discard_check.setChecked(s.confirm_discard)
        self.save_dir_input.setText(s.default_save_dir)

    @staticmethod
    def _set_combo_by_data(combo: QComboBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def collect_settings(self) -> AppSettings:
        """Build updated AppSettings from current widget values."""
        return replace(
            self._draft,
            theme=str(self.theme_combo.currentData()),
            font_family=self.font_combo.currentFont().family(),
            font_size=int(self.font_size_spin.value()),
            line_spacing=round(float(self.line_spacing_spin.value()), 2),
            word_wrap=bool(self.word_wrap_check.isChecked()),
            keyboard_visible=bool(self.kb_visible_check.isChecked()),
            key_size=str(self.key_size_combo.currentData()),
            keyboard_layout=str(self.kb_layout_combo.currentData()),
            gesture_input_enabled=bool(self.gesture_input_check.isChecked()),
            camera_index=int(self.camera_combo.currentData() or 0),
            tracking_sensitivity=round(self.track_slider.value() / 100.0, 2),
            pinch_sensitivity=round(self.pinch_slider.value() / 100.0, 2),
            gesture_debounce_ms=int(self.debounce_spin.value()),
            webcam_preview_visible=bool(self.preview_visible_check.isChecked()),
            autosave_enabled=bool(self.autosave_check.isChecked()),
            confirm_discard=bool(self.confirm_discard_check.isChecked()),
            default_save_dir=self.save_dir_input.text().strip(),
        )

    def _on_apply(self) -> None:
        updated = self.collect_settings()
        self._draft = updated
        self.settings_applied.emit(updated)

    def _on_ok(self) -> None:
        self._on_apply()
        self.accept()
