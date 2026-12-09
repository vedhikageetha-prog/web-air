"""Minimal, toggleable compact webcam preview card showing tracking status and aimed key."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class WebcamMiniPreview(QFrame):
    """Small unobtrusive webcam monitor displaying fingertip guide, status, and targeted key."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("WebcamMiniCard")
        self.setFixedSize(202, 162)
        self.setVisible(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

        self.video_label = QLabel("Starting camera...")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setFixedSize(188, 118)
        self.video_label.setStyleSheet(
            "background-color: #111318; color: #9DA6B6; border-radius: 6px; font-size: 11px;"
        )

        footer = QHBoxLayout()
        footer.setContentsMargins(2, 0, 2, 0)
        footer.setSpacing(5)
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet("color: #858E9E; font-size: 10px;")
        self.status_text = QLabel("No hand")
        self.status_text.setStyleSheet("font-size: 11px; font-weight: 500;")
        self.aim_badge = QLabel("")
        self.aim_badge.setStyleSheet("font-size: 11px; font-weight: 600; color: #60A5FA;")

        footer.addWidget(self.status_dot)
        footer.addWidget(self.status_text, 1)
        footer.addWidget(self.aim_badge)

        layout.addWidget(self.video_label)
        layout.addLayout(footer)

    def update_frame(self, image: QImage) -> None:
        """Render the latest scaled preview frame."""
        pix = QPixmap.fromImage(image).scaled(
            self.video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.video_label.setPixmap(pix)

    def update_tracking_state(
        self,
        status: str,
        is_pinched: bool = False,
        aim_label: str = "",
    ) -> None:
        """Update compact status indicator and aimed key badge."""
        self.status_text.setText(status)
        if status == "Tracking":
            self.status_dot.setStyleSheet("color: #22C55E; font-size: 10px;")
        elif status == "Error":
            self.status_dot.setStyleSheet("color: #EF4444; font-size: 10px;")
        else:
            self.status_dot.setStyleSheet("color: #F59E0B; font-size: 10px;")

        if is_pinched and aim_label:
            self.aim_badge.setText(f"PINCH {aim_label}")
            self.aim_badge.setStyleSheet("font-size: 10px; font-weight: 700; color: #22C55E;")
        elif aim_label:
            self.aim_badge.setText(f"[{aim_label}]")
            self.aim_badge.setStyleSheet("font-size: 11px; font-weight: 600; color: #60A5FA;")
        else:
            self.aim_badge.setText("PINCH" if is_pinched else "")
            self.aim_badge.setStyleSheet("font-size: 10px; font-weight: 600; color: #60A5FA;")

    def reset_view(self) -> None:
        """Clear frame and reset placeholder when webcam is stopped."""
        self.video_label.clear()
        self.video_label.setText("Camera off")
        self.aim_badge.setText("")
