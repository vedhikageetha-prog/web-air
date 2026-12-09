"""Primary Notepad writing workspace and inline Find & Replace bar."""

from __future__ import annotations

import re
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QKeySequence,
    QShortcut,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextOption,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class AirTypeEditor(QTextEdit):
    """Distraction-free UTF-8 text editor supporting Unicode, emojis, and customizable typography."""

    metrics_changed = Signal(int, int, int, int)  # words, chars, line, column

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("NotepadEditor")
        self.setAcceptRichText(False)
        self.setPlaceholderText("Start typing with your keyboard, virtual keys, or hand gestures...")
        self.setCursorWidth(2)
        self.setTabStopDistance(32.0)

        self._line_spacing: float = 1.45
        self._applied_line_spacing: float | None = None
        self._applying_format: bool = False

        self.textChanged.connect(self._emit_metrics)
        self.cursorPositionChanged.connect(self._emit_metrics)
        self.apply_typography("Segoe UI", 13, 1.45, True)

    def apply_typography(
        self,
        font_family: str,
        font_size: int,
        line_spacing: float,
        word_wrap: bool,
    ) -> None:
        """Apply readable font with crisp Unicode/emoji fallback, size, spacing, and wrapping."""
        installed = set(QFontDatabase.families())
        primary = font_family
        if installed and primary not in installed:
            primary = "Segoe UI Variable" if "Segoe UI Variable" in installed else "Segoe UI"

        font = QFont()
        font.setFamilies([primary, "Segoe UI", "Segoe UI Emoji"])
        font.setPointSize(font_size)
        font.setStyleHint(QFont.StyleHint.SansSerif)
        self.setFont(font)
        self.document().setDefaultFont(font)

        wrap_mode = (
            QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere
            if word_wrap
            else QTextOption.WrapMode.NoWrap
        )
        self.setWordWrapMode(wrap_mode)
        if self._applied_line_spacing is None or abs(line_spacing - self._applied_line_spacing) > 1e-4:
            self._apply_line_spacing(line_spacing)
        else:
            self._line_spacing = line_spacing

    def _apply_line_spacing(self, line_spacing: float) -> None:
        """Set proportional line height across blocks while preserving document dirty state."""
        self._line_spacing = line_spacing
        if self._applying_format:
            return
        self._applying_format = True
        was_modified = self.document().isModified()
        saved_cursor = self.textCursor()

        try:
            fmt = QTextBlockFormat()
            fmt.setLineHeight(
                line_spacing * 100.0,
                QTextBlockFormat.LineHeightTypes.ProportionalHeight.value,
            )
            cursor = QTextCursor(self.document())
            cursor.beginEditBlock()
            cursor.select(QTextCursor.SelectionType.Document)
            cursor.mergeBlockFormat(fmt)
            cursor.endEditBlock()
        finally:
            self.setTextCursor(saved_cursor)
            self.document().setModified(was_modified)
            self._applied_line_spacing = line_spacing
            self._applying_format = False

    def set_document_text(self, text: str) -> None:
        """Replace editor content cleanly (used on New / Open) and reset undo history."""
        self.blockSignals(True)
        self.setPlainText(text)
        self._apply_line_spacing(self._line_spacing)
        self.document().clearUndoRedoStacks()
        self.document().setModified(False)
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.setTextCursor(cursor)
        self.blockSignals(False)
        self._emit_metrics()

    # -- EditorAdapter methods for KeyboardController & EmojiPanel --

    def insert_text(self, text: str) -> None:
        """Insert text or emoji at the current cursor position without clearing content."""
        cursor = self.textCursor()
        cursor.insertText(text)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def backspace(self) -> None:
        """Delete selected text or one character before the cursor."""
        cursor = self.textCursor()
        if cursor.hasSelection():
            cursor.removeSelectedText()
        else:
            cursor.deletePreviousChar()
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def delete_forward(self) -> None:
        """Delete selected text or one character after the cursor."""
        cursor = self.textCursor()
        if cursor.hasSelection():
            cursor.removeSelectedText()
        else:
            cursor.deleteChar()
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def move_cursor(self, direction: str, keep_selection: bool = False) -> None:
        """Move text cursor in the given direction ('left', 'right', 'up', 'down')."""
        op_map = {
            "left": QTextCursor.MoveOperation.Left,
            "right": QTextCursor.MoveOperation.Right,
            "up": QTextCursor.MoveOperation.Up,
            "down": QTextCursor.MoveOperation.Down,
        }
        op = op_map.get(direction)
        if op is None:
            return
        mode = (
            QTextCursor.MoveMode.KeepAnchor
            if keep_selection
            else QTextCursor.MoveMode.MoveAnchor
        )
        cursor = self.textCursor()
        cursor.movePosition(op, mode)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def _emit_metrics(self) -> None:
        text = self.toPlainText()
        words = len(re.findall(r"\S+", text))
        chars = len(text)
        cursor = self.textCursor()
        line = cursor.blockNumber() + 1
        column = cursor.positionInBlock() + 1
        self.metrics_changed.emit(words, chars, line, column)


class FindReplaceBar(QFrame):
    """Collapsible inline Find and Replace bar inside the Notepad workspace."""

    closed = Signal()

    def __init__(self, editor: AirTypeEditor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("FindReplaceBar")
        self.editor = editor
        self._match_ranges: list[tuple[int, int]] = []
        self._current_match_idx: int = -1
        self.setVisible(False)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 8)
        root.setSpacing(6)

        # Row 1: Find
        find_row = QHBoxLayout()
        find_row.setSpacing(6)

        self.find_input = QLineEdit()
        self.find_input.setProperty("class", "CompactInput")
        self.find_input.setPlaceholderText("Find text...")
        self.find_input.textChanged.connect(self._update_matches)
        self.find_input.returnPressed.connect(self.find_next)

        self.case_check = QCheckBox("Match case")
        self.case_check.toggled.connect(self._update_matches)

        self.match_count_label = QLabel("0 matches")
        self.match_count_label.setStyleSheet("font-size: 11px; min-width: 72px;")

        self.prev_btn = QPushButton("Prev")
        self.prev_btn.setProperty("class", "CompactActionBtn")
        self.prev_btn.clicked.connect(self.find_prev)

        self.next_btn = QPushButton("Next")
        self.next_btn.setProperty("class", "CompactActionBtn")
        self.next_btn.clicked.connect(self.find_next)

        self.toggle_replace_btn = QPushButton("Replace...")
        self.toggle_replace_btn.setProperty("class", "CompactActionBtn")
        self.toggle_replace_btn.clicked.connect(self._toggle_replace_row)

        self.close_btn = QPushButton("✕")
        self.close_btn.setProperty("class", "CompactActionBtn")
        self.close_btn.setFixedWidth(28)
        self.close_btn.setToolTip("Close (Esc)")
        self.close_btn.clicked.connect(self.close_bar)

        find_row.addWidget(self.find_input, 1)
        find_row.addWidget(self.case_check)
        find_row.addWidget(self.match_count_label)
        find_row.addWidget(self.prev_btn)
        find_row.addWidget(self.next_btn)
        find_row.addWidget(self.toggle_replace_btn)
        find_row.addWidget(self.close_btn)
        root.addLayout(find_row)

        # Row 2: Replace
        self.replace_row_widget = QWidget()
        rep_row = QHBoxLayout(self.replace_row_widget)
        rep_row.setContentsMargins(0, 0, 0, 0)
        rep_row.setSpacing(6)

        self.replace_input = QLineEdit()
        self.replace_input.setProperty("class", "CompactInput")
        self.replace_input.setPlaceholderText("Replace with...")
        self.replace_input.returnPressed.connect(self.replace_current)

        self.replace_btn = QPushButton("Replace")
        self.replace_btn.setProperty("class", "CompactActionBtn")
        self.replace_btn.clicked.connect(self.replace_current)

        self.replace_all_btn = QPushButton("Replace All")
        self.replace_all_btn.setProperty("class", "CompactActionBtn")
        self.replace_all_btn.clicked.connect(self.replace_all)

        rep_row.addWidget(self.replace_input, 1)
        rep_row.addWidget(self.replace_btn)
        rep_row.addWidget(self.replace_all_btn)
        root.addWidget(self.replace_row_widget)
        self.replace_row_widget.setVisible(False)

        esc_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        esc_shortcut.activated.connect(self.close_bar)

    def open_bar(self, *, show_replace: bool = False) -> None:
        """Open Find (and optionally Replace) bar, seeding from selected text."""
        selected = self.editor.textCursor().selectedText().replace("\u2029", "\n")
        if selected and "\n" not in selected:
            self.find_input.setText(selected)
        self.replace_row_widget.setVisible(show_replace)
        self.setVisible(True)
        self.find_input.setFocus()
        self.find_input.selectAll()
        self._update_matches()

    def close_bar(self) -> None:
        """Hide Find & Replace bar, clear highlights, and return focus to editor."""
        self.setVisible(False)
        self.editor.setExtraSelections([])
        self.editor.setFocus()
        self.closed.emit()

    def _toggle_replace_row(self) -> None:
        self.replace_row_widget.setVisible(not self.replace_row_widget.isVisible())

    def _update_matches(self) -> None:
        query = self.find_input.text()
        self._match_ranges.clear()
        self._current_match_idx = -1

        if not query:
            self.match_count_label.setText("0 matches")
            self.editor.setExtraSelections([])
            return

        doc = self.editor.document()
        flags = QTextDocument.FindFlag(0)
        if self.case_check.isChecked():
            flags |= QTextDocument.FindFlag.FindCaseSensitively

        cursor = QTextCursor(doc)
        selections: list[QTextEdit.ExtraSelection] = []
        highlight_fmt = QTextCharFormat()
        highlight_fmt.setBackground(QColor(250, 204, 21, 90))

        while True:
            found = doc.find(query, cursor, flags)
            if found.isNull():
                break
            self._match_ranges.append((found.selectionStart(), found.selectionEnd()))
            extra = QTextEdit.ExtraSelection()
            extra.cursor = found
            extra.format = highlight_fmt
            selections.append(extra)
            cursor = found

        self.editor.setExtraSelections(selections)
        count = len(self._match_ranges)
        if count == 0:
            self.match_count_label.setText("No results")
        else:
            self._current_match_idx = 0
            self.match_count_label.setText(f"1 of {count}")

    def find_next(self) -> None:
        """Select the next match in the editor."""
        if not self._match_ranges:
            self._update_matches()
            if not self._match_ranges:
                return
        self._current_match_idx = (self._current_match_idx + 1) % len(self._match_ranges)
        self._select_match(self._current_match_idx)

    def find_prev(self) -> None:
        """Select the previous match in the editor."""
        if not self._match_ranges:
            self._update_matches()
            if not self._match_ranges:
                return
        self._current_match_idx = (self._current_match_idx - 1) % len(self._match_ranges)
        self._select_match(self._current_match_idx)

    def _select_match(self, idx: int) -> None:
        start, end = self._match_ranges[idx]
        cursor = self.editor.textCursor()
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        self.editor.setTextCursor(cursor)
        self.editor.ensureCursorVisible()
        self.match_count_label.setText(f"{idx + 1} of {len(self._match_ranges)}")

    def replace_current(self) -> None:
        """Replace the active match and advance to the next one."""
        query = self.find_input.text()
        if not query or not self._match_ranges:
            return
        if self._current_match_idx < 0:
            self._current_match_idx = 0

        start, end = self._match_ranges[self._current_match_idx]
        cursor = self.editor.textCursor()
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        cursor.insertText(self.replace_input.text())
        self.editor.setTextCursor(cursor)
        self._update_matches()
        if self._match_ranges:
            self._select_match(0)

    def replace_all(self) -> int:
        """Replace all matches cleanly in one undoable edit block."""
        query = self.find_input.text()
        if not query:
            return 0
        self._update_matches()
        if not self._match_ranges:
            return 0

        replacement = self.replace_input.text()
        count = len(self._match_ranges)
        cursor = self.editor.textCursor()
        cursor.beginEditBlock()
        try:
            for start, end in reversed(self._match_ranges):
                cursor.setPosition(start)
                cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
                cursor.insertText(replacement)
        finally:
            cursor.endEditBlock()
        self._update_matches()
        return count


class NotepadWorkspace(QWidget):
    """Main editor container housing FindReplaceBar and AirTypeEditor."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("EditorWorkspace")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 10, 14, 10)
        outer.setSpacing(0)

        self.container = QFrame()
        self.container.setObjectName("NotepadContainer")
        inner = QVBoxLayout(self.container)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)

        self.editor = AirTypeEditor(self.container)
        self.find_bar = FindReplaceBar(self.editor, self.container)

        inner.addWidget(self.find_bar)
        inner.addWidget(self.editor, 1)
        outer.addWidget(self.container, 1)
