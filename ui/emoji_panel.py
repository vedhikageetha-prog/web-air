"""On-demand compact Emoji Panel with 9 categories, search, recents/frequents, preview, and gestures."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.emoji_data import CATEGORY_ORDER, EmojiEntry, emojis_for_category, search_emojis
from ui.gesture_overlay import GestureCursorOverlay


class EmojiCellButton(QPushButton):
    """Single emoji grid button that preserves Qt hover rendering while updating preview."""

    hovered = Signal(object)

    def __init__(self, entry: EmojiEntry, parent: QWidget | None = None) -> None:
        super().__init__(entry.char, parent)
        self.entry = entry
        self.setProperty("class", "EmojiCellBtn")
        self.setProperty("gestureHover", "false")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedSize(38, 34)
        self.setToolTip(entry.name)

    def enterEvent(self, event) -> None:
        self.hovered.emit(self.entry)
        super().enterEvent(event)


class EmojiPanel(QFrame):
    """Collapsible emoji picker preserving editor cursor and supporting click & gesture selection."""

    emoji_selected = Signal(str)
    closed = Signal()

    COLUMNS = 9

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("EmojiPanel")
        self.setVisible(False)
        self.setFixedHeight(238)

        self._current_category = "smileys"
        self._recent: list[str] = []
        self._usage: dict[str, int] = {}
        self._category_buttons: dict[str, QPushButton] = {}
        self._emoji_buttons: list[tuple[QPushButton, EmojiEntry]] = []
        self._gesture_hovered_btn: QPushButton | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(6)

        # Header: Search + Close
        top_row = QHBoxLayout()
        top_row.setSpacing(6)

        self.search_input = QLineEdit()
        self.search_input.setProperty("class", "CompactInput")
        self.search_input.setPlaceholderText("Search emojis (e.g. smile, heart, rocket, coffee)...")
        self.search_input.textChanged.connect(self._on_search_changed)

        self.close_btn = QPushButton("✕")
        self.close_btn.setProperty("class", "CompactActionBtn")
        self.close_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.close_btn.setFixedWidth(28)
        self.close_btn.setToolTip("Close Emoji Panel")
        self.close_btn.clicked.connect(self.hide_panel)

        top_row.addWidget(self.search_input, 1)
        top_row.addWidget(self.close_btn)
        root.addLayout(top_row)

        # Category tabs
        cat_row = QHBoxLayout()
        cat_row.setSpacing(3)
        for cat_id, icon_char, cat_title in CATEGORY_ORDER:
            btn = QPushButton(icon_char)
            btn.setProperty("class", "EmojiCatBtn")
            btn.setProperty("selected", "true" if cat_id == self._current_category else "false")
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setToolTip(cat_title)
            btn.setFixedSize(30, 28)
            btn.clicked.connect(lambda _checked=False, cid=cat_id: self.select_category(cid))
            self._category_buttons[cat_id] = btn
            cat_row.addWidget(btn)
        cat_row.addStretch(1)
        self.category_title_label = QLabel("Smileys & Emotions")
        self.category_title_label.setStyleSheet("font-size: 11px; font-weight: 600;")
        cat_row.addWidget(self.category_title_label)
        root.addLayout(cat_row)

        # Emoji Grid inside ScrollArea
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(2, 2, 2, 2)
        self.grid_layout.setSpacing(4)
        self.scroll_area.setWidget(self.grid_container)
        root.addWidget(self.scroll_area, 1)

        # Hover Preview Footer
        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.preview_icon = QLabel("😀")
        self.preview_icon.setStyleSheet("font-size: 18px;")
        self.preview_name = QLabel("Hover or point at an emoji to preview")
        self.preview_name.setStyleSheet("font-size: 11px;")
        footer.addWidget(self.preview_icon)
        footer.addWidget(self.preview_name, 1)
        root.addLayout(footer)

        self.cursor_overlay = GestureCursorOverlay(self)
        self.cursor_overlay.raise_()
        self._populate_grid()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.cursor_overlay.setGeometry(self.rect())
        self.cursor_overlay.raise_()

    def set_history(self, recent: list[str], usage: dict[str, int]) -> None:
        """Update recent and frequently used emoji data."""
        self._recent = list(recent)
        self._usage = dict(usage)
        if self._current_category in {"recent", "frequent"} and not self.search_input.text().strip():
            self._populate_grid()

    def show_panel(self) -> None:
        """Show emoji panel without altering editor cursor position."""
        self.setVisible(True)
        self._populate_grid()

    def hide_panel(self) -> None:
        """Hide emoji panel and notify main window."""
        self.clear_gesture_hover()
        self.setVisible(False)
        self.closed.emit()

    def toggle_panel(self) -> bool:
        """Toggle visibility and return new visible state."""
        if self.isVisible():
            self.hide_panel()
            return False
        self.show_panel()
        return True

    def select_category(self, category_id: str) -> None:
        """Switch displayed emoji category."""
        self._current_category = category_id
        self.search_input.blockSignals(True)
        self.search_input.clear()
        self.search_input.blockSignals(False)

        for cid, btn in self._category_buttons.items():
            btn.setProperty("selected", "true" if cid == category_id else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        title = next((name for cid, _, name in CATEGORY_ORDER if cid == category_id), "Emojis")
        self.category_title_label.setText(title)
        self._populate_grid()

    def _on_search_changed(self, text: str) -> None:
        if text.strip():
            self.category_title_label.setText(f'Search: "{text.strip()}"')
        else:
            title = next(
                (name for cid, _, name in CATEGORY_ORDER if cid == self._current_category),
                "Emojis",
            )
            self.category_title_label.setText(title)
        self._populate_grid()

    def _populate_grid(self) -> None:
        self.clear_gesture_hover()
        self._emoji_buttons.clear()
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        query = self.search_input.text().strip()
        if query:
            entries = search_emojis(query)
        else:
            entries = emojis_for_category(self._current_category, self._recent, self._usage)

        if not entries:
            empty_msg = (
                "No matching emojis found."
                if query
                else "No emojis in this section yet — pick some emojis first!"
            )
            lbl = QLabel(empty_msg)
            lbl.setStyleSheet("font-size: 12px; padding: 14px;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.grid_layout.addWidget(lbl, 0, 0, 1, self.COLUMNS)
            return

        for idx, entry in enumerate(entries):
            row = idx // self.COLUMNS
            col = idx % self.COLUMNS
            btn = EmojiCellButton(entry, self.grid_container)
            btn.hovered.connect(self._update_preview)
            btn.clicked.connect(lambda _checked=False, e=entry: self._on_emoji_clicked(e))
            self.grid_layout.addWidget(btn, row, col)
            self._emoji_buttons.append((btn, entry))

    def _update_preview(self, entry: EmojiEntry) -> None:
        self.preview_icon.setText(entry.char)
        self.preview_name.setText(entry.name)

    def _on_emoji_clicked(self, entry: EmojiEntry) -> None:
        self._update_preview(entry)
        self.emoji_selected.emit(entry.char)

    # -- Gesture-to-select support --

    def update_gesture_hover(self, norm_x: float, norm_y: float) -> QPushButton | None:
        """Map normalized coordinates [0..1] over the emoji panel to category or emoji buttons."""
        if not self.isVisible():
            self.clear_gesture_hover()
            return None

        px = int(max(0.0, min(1.0, norm_x)) * max(1, self.width() - 1))
        py = int(max(0.0, min(1.0, norm_y)) * max(1, self.height() - 1))
        panel_pt = QPoint(px, py)

        candidates: list[tuple[QPushButton, EmojiEntry | None]] = []
        for btn in self._category_buttons.values():
            candidates.append((btn, None))
        candidates.append((self.close_btn, None))
        for btn, entry in self._emoji_buttons:
            candidates.append((btn, entry))

        hit_btn: QPushButton | None = None
        hit_entry: EmojiEntry | None = None

        for btn, entry in candidates:
            if not btn.isVisible():
                continue
            top_left = btn.mapTo(self, QPoint(0, 0))
            rect = btn.rect().translated(top_left)
            if rect.contains(panel_pt):
                hit_btn = btn
                hit_entry = entry
                break

        if self._gesture_hovered_btn is not hit_btn:
            if self._gesture_hovered_btn is not None:
                self._gesture_hovered_btn.setProperty("gestureHover", "false")
                self._gesture_hovered_btn.style().unpolish(self._gesture_hovered_btn)
                self._gesture_hovered_btn.style().polish(self._gesture_hovered_btn)
            self._gesture_hovered_btn = hit_btn
            if hit_btn is not None:
                hit_btn.setProperty("gestureHover", "true")
                hit_btn.style().unpolish(hit_btn)
                hit_btn.style().polish(hit_btn)
                if hit_entry is not None:
                    self._update_preview(hit_entry)

        return hit_btn

    def activate_gesture_hovered(self) -> bool:
        """Click whichever emoji, category tab, or close button is gesture-hovered."""
        if self._gesture_hovered_btn is not None:
            self.cursor_overlay.trigger_pulse()
            self._gesture_hovered_btn.click()
            return True
        return False

    def clear_gesture_hover(self) -> None:
        if self._gesture_hovered_btn is not None:
            self._gesture_hovered_btn.setProperty("gestureHover", "false")
            self._gesture_hovered_btn.style().unpolish(self._gesture_hovered_btn)
            self._gesture_hovered_btn.style().polish(self._gesture_hovered_btn)
            self._gesture_hovered_btn = None
        if hasattr(self, "cursor_overlay"):
            self.cursor_overlay.update_pointer(visible=False)
