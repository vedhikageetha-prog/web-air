"""Compact, responsive 4-row Virtual Keyboard supporting QWERTY, symbols, modifiers, and gestures."""

from __future__ import annotations

from dataclasses import dataclass
from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QSizePolicy, QWidget

from core.keyboard_controller import KeyboardController
from ui.gesture_overlay import GestureCursorOverlay


@dataclass(frozen=True)
class KeySpec:
    """Definition of a single key on the virtual keyboard grid."""

    code: str
    label: str
    span: int
    is_modifier: bool = False
    is_alpha: bool = False


ALPHA_ROWS: tuple[tuple[KeySpec, ...], ...] = (
    (
        KeySpec("TAB", "Tab", 5, is_modifier=True),
        KeySpec("Q", "q", 4, is_alpha=True),
        KeySpec("W", "w", 4, is_alpha=True),
        KeySpec("E", "e", 4, is_alpha=True),
        KeySpec("R", "r", 4, is_alpha=True),
        KeySpec("T", "t", 4, is_alpha=True),
        KeySpec("Y", "y", 4, is_alpha=True),
        KeySpec("U", "u", 4, is_alpha=True),
        KeySpec("I", "i", 4, is_alpha=True),
        KeySpec("O", "o", 4, is_alpha=True),
        KeySpec("P", "p", 4, is_alpha=True),
        KeySpec("DELETE", "Del", 5, is_modifier=True),
    ),
    (
        KeySpec("CAPS", "Caps", 6, is_modifier=True),
        KeySpec("A", "a", 4, is_alpha=True),
        KeySpec("S", "s", 4, is_alpha=True),
        KeySpec("D", "d", 4, is_alpha=True),
        KeySpec("F", "f", 4, is_alpha=True),
        KeySpec("G", "g", 4, is_alpha=True),
        KeySpec("H", "h", 4, is_alpha=True),
        KeySpec("J", "j", 4, is_alpha=True),
        KeySpec("K", "k", 4, is_alpha=True),
        KeySpec("L", "l", 4, is_alpha=True),
        KeySpec(",", ",", 4),
        KeySpec(".", ".", 4),
    ),
    (
        KeySpec("SHIFT", "Shift", 10, is_modifier=True),
        KeySpec("Z", "z", 4, is_alpha=True),
        KeySpec("X", "x", 4, is_alpha=True),
        KeySpec("C", "c", 4, is_alpha=True),
        KeySpec("V", "v", 4, is_alpha=True),
        KeySpec("B", "b", 4, is_alpha=True),
        KeySpec("N", "n", 4, is_alpha=True),
        KeySpec("M", "m", 4, is_alpha=True),
        KeySpec("BACKSPACE", "⌫ Backspace", 12, is_modifier=True),
    ),
    (
        KeySpec("LAYOUT_123", "123", 5, is_modifier=True),
        KeySpec("EMOJI", "☺ Emoji", 5, is_modifier=True),
        KeySpec("CTRL", "Ctrl", 4, is_modifier=True),
        KeySpec("SPACE", "Space", 14),
        KeySpec("ENTER", "Enter ↵", 6, is_modifier=True),
        KeySpec("LEFT", "←", 4, is_modifier=True),
        KeySpec("UP", "↑", 4, is_modifier=True),
        KeySpec("DOWN", "↓", 4, is_modifier=True),
        KeySpec("RIGHT", "→", 4, is_modifier=True),
    ),
)

SYMBOL_PAGE_0: tuple[tuple[KeySpec, ...], ...] = (
    (
        KeySpec("TAB", "Tab", 5, is_modifier=True),
        KeySpec("1", "1", 4),
        KeySpec("2", "2", 4),
        KeySpec("3", "3", 4),
        KeySpec("4", "4", 4),
        KeySpec("5", "5", 4),
        KeySpec("6", "6", 4),
        KeySpec("7", "7", 4),
        KeySpec("8", "8", 4),
        KeySpec("9", "9", 4),
        KeySpec("0", "0", 4),
        KeySpec("DELETE", "Del", 5, is_modifier=True),
    ),
    (
        KeySpec("SYM_PAGE", "#+=", 6, is_modifier=True),
        KeySpec("@", "@", 4),
        KeySpec("#", "#", 4),
        KeySpec("$", "$", 4),
        KeySpec("%", "%", 4),
        KeySpec("&", "&&", 4),  # Double ampersand prevents Qt mnemonic underline
        KeySpec("-", "-", 4),
        KeySpec("+", "+", 4),
        KeySpec("(", "(", 4),
        KeySpec(")", ")", 4),
        KeySpec("/", "/", 4),
        KeySpec("=", "=", 4),
    ),
    (
        KeySpec("SYM_PAGE", "More", 10, is_modifier=True),
        KeySpec("_", "_", 4),
        KeySpec('"', '"', 4),
        KeySpec("'", "'", 4),
        KeySpec(":", ":", 4),
        KeySpec(";", ";", 4),
        KeySpec("!", "!", 4),
        KeySpec("?", "?", 4),
        KeySpec("BACKSPACE", "⌫ Backspace", 12, is_modifier=True),
    ),
    (
        KeySpec("LAYOUT_123", "ABC", 5, is_modifier=True),
        KeySpec("EMOJI", "☺ Emoji", 5, is_modifier=True),
        KeySpec("CTRL", "Ctrl", 4, is_modifier=True),
        KeySpec("SPACE", "Space", 14),
        KeySpec("ENTER", "Enter ↵", 6, is_modifier=True),
        KeySpec("LEFT", "←", 4, is_modifier=True),
        KeySpec("UP", "↑", 4, is_modifier=True),
        KeySpec("DOWN", "↓", 4, is_modifier=True),
        KeySpec("RIGHT", "→", 4, is_modifier=True),
    ),
)

SYMBOL_PAGE_1: tuple[tuple[KeySpec, ...], ...] = (
    (
        KeySpec("TAB", "Tab", 5, is_modifier=True),
        KeySpec("[", "[", 4),
        KeySpec("]", "]", 4),
        KeySpec("{", "{", 4),
        KeySpec("}", "}", 4),
        KeySpec("<", "<", 4),
        KeySpec(">", ">", 4),
        KeySpec("\\", "\\", 4),
        KeySpec("|", "|", 4),
        KeySpec("^", "^", 4),
        KeySpec("~", "~", 4),
        KeySpec("DELETE", "Del", 5, is_modifier=True),
    ),
    (
        KeySpec("SYM_PAGE", "123", 6, is_modifier=True),
        KeySpec("*", "*", 4),
        KeySpec("±", "±", 4),
        KeySpec("×", "×", 4),
        KeySpec("÷", "÷", 4),
        KeySpec("≠", "≠", 4),
        KeySpec("≈", "≈", 4),
        KeySpec("≤", "≤", 4),
        KeySpec("≥", "≥", 4),
        KeySpec("√", "√", 4),
        KeySpec("∞", "∞", 4),
        KeySpec("°", "°", 4),
    ),
    (
        KeySpec("SYM_PAGE", "Back", 10, is_modifier=True),
        KeySpec("€", "€", 4),
        KeySpec("£", "£", 4),
        KeySpec("¥", "¥", 4),
        KeySpec("•", "•", 4),
        KeySpec(",", ",", 4),
        KeySpec(".", ".", 4),
        KeySpec("`", "`", 4),
        KeySpec("BACKSPACE", "⌫ Backspace", 12, is_modifier=True),
    ),
    (
        KeySpec("LAYOUT_123", "ABC", 5, is_modifier=True),
        KeySpec("EMOJI", "☺ Emoji", 5, is_modifier=True),
        KeySpec("CTRL", "Ctrl", 4, is_modifier=True),
        KeySpec("SPACE", "Space", 14),
        KeySpec("ENTER", "Enter ↵", 6, is_modifier=True),
        KeySpec("LEFT", "←", 4, is_modifier=True),
        KeySpec("UP", "↑", 4, is_modifier=True),
        KeySpec("DOWN", "↓", 4, is_modifier=True),
        KeySpec("RIGHT", "→", 4, is_modifier=True),
    ),
)

KEY_SIZE_CONFIG = {
    "small": {"row_height": 34, "max_width": 780, "spacing": 5},
    "medium": {"row_height": 40, "max_width": 880, "spacing": 6},
    "large": {"row_height": 46, "max_width": 980, "spacing": 7},
}


class VirtualKeyButton(QPushButton):
    """Individual virtual keyboard key with non-focus-stealing behavior and crisp press feedback."""

    def __init__(self, spec: KeySpec, parent: QWidget | None = None) -> None:
        super().__init__(spec.label, parent)
        self.spec = spec
        self.setProperty("class", "VKey")
        self.setProperty("role", "modifier" if spec.is_modifier else "char")
        self.setProperty("gestureHover", "false")
        self.setProperty("pressedVisual", "false")
        self.setProperty("activeToggle", "false")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def flash_pressed(self) -> None:
        """Show brief pressed animation regardless of input source (mouse or gesture)."""
        self.setProperty("pressedVisual", "true")
        self._repolish()
        QTimer.singleShot(120, self._clear_pressed)

    def _clear_pressed(self) -> None:
        self.setProperty("pressedVisual", "false")
        self._repolish()

    def set_gesture_hover(self, hovered: bool) -> None:
        val = "true" if hovered else "false"
        if self.property("gestureHover") != val:
            self.setProperty("gestureHover", val)
            self._repolish()

    def set_active_toggle(self, active: bool) -> None:
        val = "true" if active else "false"
        if self.property("activeToggle") != val:
            self.setProperty("activeToggle", val)
            self._repolish()

    def _repolish(self) -> None:
        self.style().unpolish(self)
        self.style().polish(self)


class VirtualKeyboardWidget(QWidget):
    """Compact on-screen QWERTY & Symbols virtual keyboard driven by mouse or hand gestures."""

    key_activated = Signal(str)

    def __init__(self, controller: KeyboardController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._key_size_mode = "medium"
        self._buttons: list[VirtualKeyButton] = []
        self._gesture_hovered_btn: VirtualKeyButton | None = None

        outer = QHBoxLayout(self)
        outer.setContentsMargins(12, 8, 12, 8)
        outer.setSpacing(0)

        self.grid_host = QWidget()
        self.grid_layout = QGridLayout(self.grid_host)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(6)
        for col in range(50):
            self.grid_layout.setColumnStretch(col, 1)

        outer.addStretch(1)
        outer.addWidget(self.grid_host, 10)
        outer.addStretch(1)

        self.cursor_overlay = GestureCursorOverlay(self.grid_host)
        self.cursor_overlay.raise_()

        self.set_key_size("medium")
        self.rebuild_layout()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.cursor_overlay.setGeometry(self.grid_host.rect())
        self.cursor_overlay.raise_()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.cursor_overlay.setGeometry(self.grid_host.rect())
        self.cursor_overlay.raise_()

    def set_key_size(self, size_mode: str) -> None:
        """Apply 'small', 'medium', or 'large' key geometry."""
        if size_mode not in KEY_SIZE_CONFIG:
            size_mode = "medium"
        self._key_size_mode = size_mode
        cfg = KEY_SIZE_CONFIG[size_mode]
        self.grid_host.setMaximumWidth(cfg["max_width"])
        self.grid_layout.setSpacing(cfg["spacing"])
        for btn in self._buttons:
            btn.setFixedHeight(cfg["row_height"])
        total_h = cfg["row_height"] * 4 + cfg["spacing"] * 3 + 18
        self.setFixedHeight(total_h)

    def _active_rows(self) -> tuple[tuple[KeySpec, ...], ...]:
        if self.controller.layout_mode == "symbols":
            return SYMBOL_PAGE_1 if self.controller.symbol_page == 1 else SYMBOL_PAGE_0
        return ALPHA_ROWS

    def rebuild_layout(self) -> None:
        """Render the current layout (Alpha or Symbols page) cleanly."""
        self.clear_gesture_hover()
        self._buttons.clear()
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        cfg = KEY_SIZE_CONFIG[self._key_size_mode]
        rows = self._active_rows()
        for row_idx, row_specs in enumerate(rows):
            col_cursor = 0
            for spec in row_specs:
                btn = VirtualKeyButton(spec, self.grid_host)
                btn.setFixedHeight(cfg["row_height"])
                btn.clicked.connect(lambda _checked=False, b=btn: self._on_button_clicked(b))
                self.grid_layout.addWidget(btn, row_idx, col_cursor, 1, spec.span)
                self._buttons.append(btn)
                col_cursor += spec.span

        self.refresh_modifier_visuals()
        self.cursor_overlay.setGeometry(self.grid_host.rect())
        self.cursor_overlay.raise_()

    def refresh_modifier_visuals(self) -> None:
        """Update alpha key case labels and Shift/Caps/Ctrl active states."""
        upper = self.controller.effective_uppercase()
        for btn in self._buttons:
            if btn.spec.is_alpha:
                btn.setText(btn.spec.code.upper() if upper else btn.spec.code.lower())
            elif btn.spec.code == "SHIFT":
                btn.set_active_toggle(self.controller.shift_active)
            elif btn.spec.code == "CAPS":
                btn.set_active_toggle(self.controller.caps_lock)
            elif btn.spec.code == "CTRL":
                btn.set_active_toggle(self.controller.ctrl_active)

    def _on_button_clicked(self, btn: VirtualKeyButton) -> None:
        btn.flash_pressed()
        self.key_activated.emit(btn.spec.code)

    def find_button_by_code(self, code: str) -> VirtualKeyButton | None:
        """Helper for tests and programmatic interaction."""
        for btn in self._buttons:
            if btn.spec.code == code:
                return btn
        return None

    def update_gesture_hover(self, norm_x: float, norm_y: float) -> VirtualKeyButton | None:
        """Map normalized coordinates [0..1] to a key button with edge hysteresis."""
        if not self.isVisible() or not self._buttons:
            self.clear_gesture_hover()
            return None

        w = max(1, self.grid_host.width())
        h = max(1, self.grid_host.height())
        px = int(max(0.0, min(1.0, norm_x)) * (w - 1))
        py = int(max(0.0, min(1.0, norm_y)) * (h - 1))
        target_pt = QPoint(px, py)

        # Keep existing hovered key inside an expanded margin unless clearly inside another key core
        current = self._gesture_hovered_btn
        hit: VirtualKeyButton | None = None

        for btn in self._buttons:
            if btn.geometry().adjusted(-1, -1, 1, 1).contains(target_pt):
                if current is not None and btn is not current:
                    if not btn.geometry().adjusted(3, 3, -3, -3).contains(target_pt):
                        if current.geometry().adjusted(-4, -4, 4, 4).contains(target_pt):
                            hit = current
                            break
                hit = btn
                break

        if hit is None:
            if current is not None and current.geometry().adjusted(-4, -4, 4, 4).contains(target_pt):
                hit = current
            else:
                best_dist = 10**9
                for btn in self._buttons:
                    center = btn.geometry().center()
                    d = abs(center.x() - px) + abs(center.y() - py)
                    if d < best_dist:
                        best_dist = d
                        hit = btn

        if self._gesture_hovered_btn is not hit:
            if self._gesture_hovered_btn is not None:
                self._gesture_hovered_btn.set_gesture_hover(False)
            self._gesture_hovered_btn = hit
            if hit is not None:
                hit.set_gesture_hover(True)

        return hit

    def activate_gesture_hovered(self) -> str | None:
        """Trigger a keypress on whichever key is currently hovered by webcam gesture."""
        if self._gesture_hovered_btn is None:
            return None
        code = self._gesture_hovered_btn.spec.code
        self.cursor_overlay.trigger_pulse()
        self._on_button_clicked(self._gesture_hovered_btn)
        return code

    def clear_gesture_hover(self) -> None:
        """Clear gesture hover highlight cleanly."""
        if self._gesture_hovered_btn is not None:
            self._gesture_hovered_btn.set_gesture_hover(False)
            self._gesture_hovered_btn = None
        if hasattr(self, "cursor_overlay"):
            self.cursor_overlay.update_pointer(visible=False)

    def hovered_key_display(self) -> str:
        """Return readable label for the currently gesture-targeted key."""
        if self._gesture_hovered_btn is None:
            return ""
        return self._gesture_hovered_btn.text().replace("&&", "&")
