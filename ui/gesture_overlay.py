"""Smooth 60 FPS interpolated fingertip cursor & pinch-progress overlay for webcam keypad."""

from __future__ import annotations

import math
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget


class GestureCursorOverlay(QWidget):
    """Click-through overlay drawing 60Hz-interpolated fingertip reticle and pinch arc."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._active = False
        self._target_pos = QPointF(0.5, 0.5)
        self._draw_pos = QPointF(0.5, 0.5)
        self._progress = 0.0
        self._pinched = False
        self._flash_alpha = 0
        self._accent = QColor("#3B82F6")
        self._success = QColor("#22C55E")

        self._interp_timer = QTimer(self)
        self._interp_timer.setInterval(16)
        self._interp_timer.timeout.connect(self._tick_animation)

    def set_colors(self, accent_hex: str, success_hex: str) -> None:
        self._accent = QColor(accent_hex)
        self._success = QColor(success_hex)

    def update_pointer(
        self,
        *,
        visible: bool,
        norm_x: float = 0.0,
        norm_y: float = 0.0,
        pinch_progress: float = 0.0,
        is_pinched: bool = False,
    ) -> None:
        """Update fingertip target coordinates and start smooth 60Hz visual easing."""
        was_active = self._active
        self._active = visible
        self._target_pos = QPointF(max(0.0, min(1.0, norm_x)), max(0.0, min(1.0, norm_y)))
        self._progress = max(0.0, min(1.0, pinch_progress))
        self._pinched = is_pinched

        if not visible:
            if not self._flash_alpha:
                self._interp_timer.stop()
            self.update()
            return

        if not was_active:
            self._draw_pos = QPointF(self._target_pos)
        if not self._interp_timer.isActive():
            self._interp_timer.start()
        self.update()

    def trigger_pulse(self) -> None:
        """Show a crisp confirmation pulse when a pinch keypress registers."""
        self._flash_alpha = 210
        if not self._interp_timer.isActive():
            self._interp_timer.start()
        self.update()

    def _tick_animation(self) -> None:
        changed = False
        if self._active:
            dx = self._target_pos.x() - self._draw_pos.x()
            dy = self._target_pos.y() - self._draw_pos.y()
            if math.hypot(dx, dy) > 0.001:
                self._draw_pos = QPointF(
                    self._draw_pos.x() + 0.45 * dx,
                    self._draw_pos.y() + 0.45 * dy,
                )
                changed = True
            elif self._draw_pos != self._target_pos:
                self._draw_pos = QPointF(self._target_pos)
                changed = True

        if self._flash_alpha > 0:
            self._flash_alpha = max(0, self._flash_alpha - 28)
            changed = True

        if not changed and not self._active:
            self._interp_timer.stop()
        if changed:
            self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        if not self._active and self._flash_alpha == 0:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        cx = self._draw_pos.x() * max(1, self.width() - 1)
        cy = self._draw_pos.y() * max(1, self.height() - 1)
        center = QPointF(cx, cy)

        base_color = self._success if self._pinched else self._accent

        if self._flash_alpha > 0:
            pulse_c = QColor(self._success)
            pulse_c.setAlpha(self._flash_alpha // 2)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(pulse_c)
            painter.drawEllipse(center, 20.0, 20.0)

        if self._active:
            ring_pen = QPen(QColor(base_color.red(), base_color.green(), base_color.blue(), 115), 2.0)
            painter.setPen(ring_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            radius = 13.5 - (4.5 * self._progress)
            painter.drawEllipse(center, radius, radius)

            if self._progress > 0.02:
                arc_pen = QPen(base_color, 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                painter.setPen(arc_pen)
                rect = QRectF(cx - radius, cy - radius, radius * 2.0, radius * 2.0)
                painter.drawArc(rect, 90 * 16, int(-self._progress * 360 * 16))

            painter.setPen(QPen(QColor(255, 255, 255, 225), 1.5))
            painter.setBrush(base_color)
            painter.drawEllipse(center, 4.5, 4.5)

        painter.end()
