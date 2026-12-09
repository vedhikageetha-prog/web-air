"""Minimal bottom status bar showing document metrics, save state, and webcam status."""

from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget


class AirTypeStatusBar(QWidget):
    """Compact status bar displaying words, characters, cursor position, format, and webcam state."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("StatusBar")
        self.setFixedHeight(26)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 2, 12, 2)
        layout.setSpacing(6)

        self.words_label = self._make_label("Words: 0")
        self.chars_label = self._make_label("Chars: 0")
        self.cursor_label = self._make_label("Ln 1, Col 1")

        self.format_label = self._make_label("UTF-8 • TXT")
        self.save_label = self._make_label("Saved")
        self.webcam_label = self._make_label("Webcam: Off")
        self.webcam_label.setVisible(False)

        layout.addWidget(self.words_label)
        layout.addWidget(self._divider())
        layout.addWidget(self.chars_label)
        layout.addWidget(self._divider())
        layout.addWidget(self.cursor_label)
        layout.addStretch(1)
        layout.addWidget(self.webcam_label)
        self.webcam_divider = self._divider()
        self.webcam_divider.setVisible(False)
        layout.addWidget(self.webcam_divider)
        layout.addWidget(self.format_label)
        layout.addWidget(self._divider())
        layout.addWidget(self.save_label)

    def _make_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setProperty("class", "StatusText")
        return lbl

    def _divider(self) -> QLabel:
        lbl = QLabel("|")
        lbl.setProperty("class", "StatusDivider")
        return lbl

    def update_metrics(self, word_count: int, char_count: int, line: int, column: int) -> None:
        """Update word count, character count, and line/column cursor coordinates."""
        self.words_label.setText(f"Words: {word_count}")
        self.chars_label.setText(f"Chars: {char_count}")
        self.cursor_label.setText(f"Ln {line}, Col {column}")

    def update_document_status(self, format_badge: str, save_status: str) -> None:
        """Update document encoding/format label and save state."""
        self.format_label.setText(format_badge)
        self.save_label.setText(save_status)

    def update_webcam_status(self, enabled: bool, status_text: str = "Off") -> None:
        """Show or hide live webcam status when webcam mode is active."""
        self.webcam_label.setVisible(enabled)
        self.webcam_divider.setVisible(enabled)
        self.webcam_label.setText(f"Webcam: {status_text}")
