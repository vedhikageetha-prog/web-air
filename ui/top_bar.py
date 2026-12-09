"""Compact top application bar with centered document status, quick toggles, and window controls."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QWidget

from ui.icons import render_svg_icon
from ui.theme_manager import ThemePalette


class TopAppBar(QWidget):
    """Minimal application header displaying branding, centered active document, toggles, and controls."""

    theme_toggle_requested = Signal()
    webcam_toggle_requested = Signal()
    settings_requested = Signal()
    minimize_requested = Signal()
    maximize_restore_requested = Signal()
    close_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TopAppBar")
        self.setFixedHeight(40)
        self._drag_offset: QPoint | None = None
        self._palette: ThemePalette | None = None
        self._webcam_active = False
        self._is_maximized = False

        grid = QGridLayout(self)
        grid.setContentsMargins(12, 4, 8, 4)
        grid.setSpacing(0)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 0)
        grid.setColumnStretch(2, 1)

        # Left: Icon + Brand
        left_widget = QWidget()
        left_layout = QHBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        self.logo_label = QLabel()
        self.logo_label.setFixedSize(20, 20)
        self.title_label = QLabel("AirType")
        self.title_label.setObjectName("AppTitleLabel")
        left_layout.addWidget(self.logo_label)
        left_layout.addWidget(self.title_label)
        left_layout.addStretch(1)

        # Center: Document Name + Unsaved Indicator (always optically centered)
        center_widget = QWidget()
        center_layout = QHBoxLayout(center_widget)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(6)
        self.doc_label = QLabel("Untitled.txt")
        self.doc_label.setObjectName("DocNameLabel")
        self.modified_badge = QLabel("● Unsaved")
        self.modified_badge.setObjectName("ModifiedBadge")
        self.modified_badge.setVisible(False)
        center_layout.addWidget(self.doc_label)
        center_layout.addWidget(self.modified_badge)

        # Right: Theme toggle, Webcam toggle, Settings, Window controls
        right_widget = QWidget()
        right_layout = QHBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(4)
        right_layout.addStretch(1)

        self.theme_btn = QPushButton()
        self.theme_btn.setProperty("class", "TopIconBtn")
        self.theme_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.theme_btn.setToolTip("Toggle Light / Dark theme")
        self.theme_btn.clicked.connect(self.theme_toggle_requested.emit)

        self.webcam_btn = QPushButton("Webcam")
        self.webcam_btn.setProperty("class", "TopIconBtn")
        self.webcam_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.webcam_btn.setToolTip("Toggle Webcam Gesture Keypad (Ctrl+Shift+W)")
        self.webcam_btn.clicked.connect(self.webcam_toggle_requested.emit)

        self.settings_btn = QPushButton()
        self.settings_btn.setProperty("class", "TopIconBtn")
        self.settings_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.settings_btn.setToolTip("Settings")
        self.settings_btn.clicked.connect(self.settings_requested.emit)

        self.min_btn = QPushButton()
        self.min_btn.setProperty("class", "WindowCtrlBtn")
        self.min_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.min_btn.setToolTip("Minimize")
        self.min_btn.clicked.connect(self.minimize_requested.emit)

        self.max_btn = QPushButton()
        self.max_btn.setProperty("class", "WindowCtrlBtn")
        self.max_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.max_btn.setToolTip("Maximize")
        self.max_btn.clicked.connect(self.maximize_restore_requested.emit)

        self.close_btn = QPushButton()
        self.close_btn.setObjectName("CloseWindowBtn")
        self.close_btn.setProperty("class", "WindowCtrlBtn")
        self.close_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.close_btn.setToolTip("Close AirType")
        self.close_btn.clicked.connect(self.close_requested.emit)

        right_layout.addWidget(self.theme_btn)
        right_layout.addWidget(self.webcam_btn)
        right_layout.addWidget(self.settings_btn)
        right_layout.addSpacing(4)
        right_layout.addWidget(self.min_btn)
        right_layout.addWidget(self.max_btn)
        right_layout.addWidget(self.close_btn)

        grid.addWidget(left_widget, 0, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(center_widget, 0, 1, Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(right_widget, 0, 2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def set_document_info(self, name: str, is_modified: bool) -> None:
        """Update displayed document name and unsaved indicator."""
        self.doc_label.setText(name)
        self.modified_badge.setVisible(is_modified)

    def set_webcam_active(self, active: bool) -> None:
        """Update webcam toggle button visual state."""
        self._webcam_active = active
        self.webcam_btn.setProperty("active", "true" if active else "false")
        self.webcam_btn.setText("Webcam On" if active else "Webcam")
        self.webcam_btn.style().unpolish(self.webcam_btn)
        self.webcam_btn.style().polish(self.webcam_btn)
        if self._palette is not None:
            self.apply_palette(self._palette)

    def set_maximized_state(self, maximized: bool) -> None:
        """Update maximize/restore icon state."""
        self._is_maximized = maximized
        self.max_btn.setToolTip("Restore" if maximized else "Maximize")
        if self._palette is not None:
            self.apply_palette(self._palette)

    def apply_palette(self, palette: ThemePalette) -> None:
        """Refresh themed SVG icons."""
        self._palette = palette
        logo_icon = render_svg_icon("app_logo", palette.text_primary, 20, accent=palette.accent)
        self.logo_label.setPixmap(logo_icon.pixmap(20, 20))

        theme_icon_name = "theme_light" if palette.is_dark else "theme_dark"
        self.theme_btn.setIcon(render_svg_icon(theme_icon_name, palette.text_secondary, 15))

        cam_color = palette.accent if self._webcam_active else palette.text_secondary
        self.webcam_btn.setIcon(render_svg_icon("camera", cam_color, 15))
        self.settings_btn.setIcon(render_svg_icon("settings", palette.text_secondary, 15))

        self.min_btn.setIcon(render_svg_icon("minimize", palette.text_secondary, 13))
        max_icon = "restore" if self._is_maximized else "maximize"
        self.max_btn.setIcon(render_svg_icon(max_icon, palette.text_secondary, 13))
        self.close_btn.setIcon(render_svg_icon("close", palette.text_secondary, 13))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            if win is not None and not win.isMaximized() and not win.isFullScreen():
                self._drag_offset = event.globalPosition().toPoint() - win.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            win = self.window()
            if win is not None and not win.isMaximized() and not win.isFullScreen():
                win.move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximize_restore_requested.emit()
        super().mouseDoubleClickEvent(event)
