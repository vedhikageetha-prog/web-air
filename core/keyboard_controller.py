"""Virtual keyboard state machine (Shift, Caps Lock, Ctrl, layouts) and editing actions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol


class EditorAdapter(Protocol):
    """Abstract interface for editor operations used by the keyboard controller."""

    def insert_text(self, text: str) -> None: ...
    def backspace(self) -> None: ...
    def delete_forward(self) -> None: ...
    def move_cursor(self, direction: str, keep_selection: bool = False) -> None: ...
    def select_all(self) -> None: ...
    def copy(self) -> None: ...
    def paste(self) -> None: ...
    def cut(self) -> None: ...
    def undo(self) -> None: ...
    def redo(self) -> None: ...


@dataclass
class KeyPressOutcome:
    """Describes the result of processing a virtual key press."""

    action: str
    text_inserted: str = ""
    toggle_emoji: bool = False
    shortcut_command: str | None = None


class KeyboardController:
    """Manages virtual keyboard modifiers, layouts, and non-destructive editor input."""

    def __init__(self, shortcut_callback: Callable[[str], None] | None = None) -> None:
        self.shift_active: bool = False
        self.caps_lock: bool = False
        self.ctrl_active: bool = False
        self.layout_mode: str = "alpha"  # "alpha" | "symbols"
        self.symbol_page: int = 0  # 0 | 1
        self.shortcut_callback = shortcut_callback

    def effective_uppercase(self) -> bool:
        """Return True when typed letters should be uppercase (Caps XOR Shift)."""
        return self.caps_lock ^ self.shift_active

    def set_layout_mode(self, mode: str) -> None:
        """Switch between 'alpha' and 'symbols' without touching editor content."""
        if mode in {"alpha", "symbols"}:
            self.layout_mode = mode
            self.shift_active = False
            if mode == "alpha":
                self.symbol_page = 0

    def display_label_for_alpha(self, letter: str) -> str:
        """Return key cap text for an alphabetic key based on Shift/Caps Lock."""
        return letter.upper() if self.effective_uppercase() else letter.lower()

    def process_key(self, key_code: str, editor: EditorAdapter) -> KeyPressOutcome:
        """Execute a key press on the target editor and update modifier states."""
        if key_code == "SHIFT":
            self.shift_active = not self.shift_active
            return KeyPressOutcome(action="modifier_shift")

        if key_code == "CAPS":
            self.caps_lock = not self.caps_lock
            return KeyPressOutcome(action="modifier_caps")

        if key_code == "CTRL":
            self.ctrl_active = not self.ctrl_active
            return KeyPressOutcome(action="modifier_ctrl")

        if key_code == "LAYOUT_123":
            next_mode = "symbols" if self.layout_mode == "alpha" else "alpha"
            self.set_layout_mode(next_mode)
            return KeyPressOutcome(action=f"layout_{next_mode}")

        if key_code == "SYM_PAGE":
            self.symbol_page = 1 if self.symbol_page == 0 else 0
            return KeyPressOutcome(action=f"symbol_page_{self.symbol_page}")

        if key_code == "EMOJI":
            return KeyPressOutcome(action="toggle_emoji", toggle_emoji=True)

        if key_code == "BACKSPACE":
            editor.backspace()
            self.ctrl_active = False
            return KeyPressOutcome(action="backspace")

        if key_code == "DELETE":
            editor.delete_forward()
            self.ctrl_active = False
            return KeyPressOutcome(action="delete")

        if key_code == "ENTER":
            editor.insert_text("\n")
            self.shift_active = False
            self.ctrl_active = False
            return KeyPressOutcome(action="insert", text_inserted="\n")

        if key_code == "TAB":
            editor.insert_text("\t")
            self.shift_active = False
            self.ctrl_active = False
            return KeyPressOutcome(action="insert", text_inserted="\t")

        if key_code == "SPACE":
            editor.insert_text(" ")
            self.shift_active = False
            self.ctrl_active = False
            return KeyPressOutcome(action="insert", text_inserted=" ")

        if key_code in {"LEFT", "RIGHT", "UP", "DOWN"}:
            editor.move_cursor(key_code.lower(), keep_selection=self.shift_active)
            self.ctrl_active = False
            return KeyPressOutcome(action=f"move_{key_code.lower()}")

        # Handle Ctrl+Key shortcuts when Ctrl modifier is active
        if self.ctrl_active:
            cmd = key_code.lower()
            self.ctrl_active = False
            self.shift_active = False
            handled = self._dispatch_ctrl_shortcut(cmd, editor)
            return KeyPressOutcome(
                action="shortcut" if handled else "shortcut_noop",
                shortcut_command=cmd if handled else None,
            )

        # Normal character insertion
        if len(key_code) == 1 and key_code.isalpha() and self.layout_mode == "alpha":
            char = key_code.upper() if self.effective_uppercase() else key_code.lower()
        else:
            char = key_code

        editor.insert_text(char)
        if self.shift_active:
            self.shift_active = False
        return KeyPressOutcome(action="insert", text_inserted=char)

    def _dispatch_ctrl_shortcut(self, cmd: str, editor: EditorAdapter) -> bool:
        """Handle standard Ctrl+Key actions on the editor or main window."""
        if cmd == "a":
            editor.select_all()
            return True
        if cmd == "c":
            editor.copy()
            return True
        if cmd == "v":
            editor.paste()
            return True
        if cmd == "x":
            editor.cut()
            return True
        if cmd == "z":
            editor.undo()
            return True
        if cmd == "y":
            editor.redo()
            return True
        if cmd in {"s", "f", "h", "n", "o"} and self.shortcut_callback is not None:
            self.shortcut_callback(cmd)
            return True
        return False
