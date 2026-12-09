"""Tests for virtual keyboard input, Shift, Caps Lock, Backspace/Delete, Ctrl, and layout switches."""

from __future__ import annotations

from PySide6.QtTest import QTest
from PySide6.QtCore import Qt


def test_virtual_keyboard_typing_at_cursor_without_erasing(qapp, window_factory) -> None:
    win = window_factory()
    win.editor.insert_text("ac")
    cursor = win.editor.textCursor()
    cursor.setPosition(1)
    win.editor.setTextCursor(cursor)

    btn_b = win.virtual_keyboard.find_button_by_code("B")
    assert btn_b is not None
    QTest.mouseClick(btn_b, Qt.MouseButton.LeftButton)
    qapp.processEvents()

    assert win.editor.toPlainText() == "abc"
    assert win.editor.textCursor().position() == 2


def test_shift_and_caps_lock_behavior(qapp, window_factory) -> None:
    win = window_factory()
    vk = win.virtual_keyboard

    # One-shot Shift: first letter uppercase, next letter lowercase
    QTest.mouseClick(vk.find_button_by_code("SHIFT"), Qt.MouseButton.LeftButton)
    assert win.keyboard_controller.shift_active is True
    assert vk.find_button_by_code("A").text() == "A"

    QTest.mouseClick(vk.find_button_by_code("H"), Qt.MouseButton.LeftButton)
    assert win.keyboard_controller.shift_active is False
    assert vk.find_button_by_code("A").text() == "a"

    QTest.mouseClick(vk.find_button_by_code("I"), Qt.MouseButton.LeftButton)
    assert win.editor.toPlainText() == "Hi"

    # Caps Lock persistent uppercase; Shift temporarily inverts it
    QTest.mouseClick(vk.find_button_by_code("CAPS"), Qt.MouseButton.LeftButton)
    assert win.keyboard_controller.caps_lock is True
    QTest.mouseClick(vk.find_button_by_code("A"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("B"), Qt.MouseButton.LeftButton)
    assert win.editor.toPlainText() == "HiAB"

    QTest.mouseClick(vk.find_button_by_code("SHIFT"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("C"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("D"), Qt.MouseButton.LeftButton)
    assert win.editor.toPlainText() == "HiABcD"


def test_backspace_delete_arrows_and_ctrl_shortcuts(qapp, window_factory) -> None:
    win = window_factory()
    vk = win.virtual_keyboard
    win.editor.insert_text("abcd")

    # Move left once -> between c and d
    QTest.mouseClick(vk.find_button_by_code("LEFT"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("BACKSPACE"), Qt.MouseButton.LeftButton)
    assert win.editor.toPlainText() == "abd"

    QTest.mouseClick(vk.find_button_by_code("DELETE"), Qt.MouseButton.LeftButton)
    assert win.editor.toPlainText() == "ab"

    # Ctrl+Z undoes deletion and Ctrl+Y redoes it
    QTest.mouseClick(vk.find_button_by_code("CTRL"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("Z"), Qt.MouseButton.LeftButton)
    assert win.editor.toPlainText() == "abcd"

    QTest.mouseClick(vk.find_button_by_code("CTRL"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("Y"), Qt.MouseButton.LeftButton)
    assert win.editor.toPlainText() == "ab"


def test_number_and_symbol_layout_preserves_text_and_cursor(qapp, window_factory) -> None:
    win = window_factory()
    vk = win.virtual_keyboard

    win.editor.insert_text("Val:")
    cursor_before = win.editor.textCursor().position()

    # Switch to 123 symbols layout
    QTest.mouseClick(vk.find_button_by_code("LAYOUT_123"), Qt.MouseButton.LeftButton)
    qapp.processEvents()
    assert win.keyboard_controller.layout_mode == "symbols"
    assert win.editor.toPlainText() == "Val:"
    assert win.editor.textCursor().position() == cursor_before

    # Type digits and symbols including escaped ampersand
    QTest.mouseClick(vk.find_button_by_code("1"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("2"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("&"), Qt.MouseButton.LeftButton)
    assert win.editor.toPlainText() == "Val:12&"

    # Page 2 math/brackets
    QTest.mouseClick(vk.find_button_by_code("SYM_PAGE"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("["), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("±"), Qt.MouseButton.LeftButton)
    QTest.mouseClick(vk.find_button_by_code("]"), Qt.MouseButton.LeftButton)
    assert win.editor.toPlainText() == "Val:12&[±]"

    # Switch back to Alpha without losing content
    QTest.mouseClick(vk.find_button_by_code("LAYOUT_123"), Qt.MouseButton.LeftButton)
    assert win.keyboard_controller.layout_mode == "alpha"
    assert win.editor.toPlainText() == "Val:12&[±]"


def test_virtual_keyboard_gesture_edge_hysteresis(qapp, window_factory) -> None:
    win = window_factory()
    vk = win.virtual_keyboard
    btn_q = vk.find_button_by_code("Q")
    btn_w = vk.find_button_by_code("W")
    assert btn_q is not None and btn_w is not None

    host_w = max(1, vk.grid_host.width())
    host_h = max(1, vk.grid_host.height())

    # Aim right at center of Q
    qc = btn_q.geometry().center()
    hit1 = vk.update_gesture_hover(qc.x() / host_w, qc.y() / host_h)
    assert hit1 is btn_q

    # Drift just 1px into the gutter between Q and W -> stays locked on Q (no border flicker)
    edge_x = btn_q.geometry().right() + 2
    hit2 = vk.update_gesture_hover(edge_x / host_w, qc.y() / host_h)
    assert hit2 is btn_q

    # Move squarely into center of W -> switches cleanly to W
    wc = btn_w.geometry().center()
    hit3 = vk.update_gesture_hover(wc.x() / host_w, wc.y() / host_h)
    assert hit3 is btn_w
