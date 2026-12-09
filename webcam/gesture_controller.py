"""Precision One-Euro hand smoothing, palm-aware pinch stabilization, and gesture worker thread."""

from __future__ import annotations

import math
import time

import cv2
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from webcam.camera_manager import CameraError, CameraManager
from webcam.hand_tracker import HandLandmarksData, HandTracker, HandTrackerError


class OneEuroFilter1D:
    """Adaptive velocity-aware low-pass filter eliminating tremor without sweep lag."""

    def __init__(
        self,
        min_cutoff: float = 1.1,
        beta: float = 0.08,
        d_cutoff: float = 1.0,
    ) -> None:
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self._x_prev: float | None = None
        self._dx_prev: float = 0.0
        self._t_prev: float | None = None

    @staticmethod
    def _alpha(cutoff: float, dt: float) -> float:
        tau = 1.0 / (2.0 * math.pi * max(1e-4, cutoff))
        return 1.0 / (1.0 + tau / max(1e-4, dt))

    def reset(self) -> None:
        self._x_prev = None
        self._dx_prev = 0.0
        self._t_prev = None

    def filter(self, x: float, timestamp_s: float) -> float:
        if self._x_prev is None or self._t_prev is None:
            self._x_prev = x
            self._dx_prev = 0.0
            self._t_prev = timestamp_s
            return x

        dt = max(1e-3, min(0.25, timestamp_s - self._t_prev))
        dx = (x - self._x_prev) / dt

        a_d = self._alpha(self.d_cutoff, dt)
        edx = a_d * dx + (1.0 - a_d) * self._dx_prev

        cutoff = self.min_cutoff + self.beta * abs(edx)
        a = self._alpha(cutoff, dt)
        x_hat = a * x + (1.0 - a) * self._x_prev

        self._x_prev = x_hat
        self._dx_prev = edx
        self._t_prev = timestamp_s
        return x_hat


class CursorSmoother:
    """One-Euro cursor filter with micro-deadband and ergonomic active-zone mapping."""

    MICRO_DEADBAND = 0.0022

    def __init__(
        self,
        tracking_sensitivity: float = 0.55,
        x_min: float = 0.15,
        x_max: float = 0.85,
        y_min: float = 0.18,
        y_max: float = 0.78,
    ) -> None:
        self.x_min = x_min
        self.x_max = x_max
        self.y_min = y_min
        self.y_max = y_max
        self._fx = OneEuroFilter1D()
        self._fy = OneEuroFilter1D()
        self._sx: float | None = None
        self._sy: float | None = None
        self._last_palm: tuple[float, float] | None = None
        self.tracking_sensitivity = tracking_sensitivity
        self.set_sensitivity(tracking_sensitivity)

    def set_sensitivity(self, sensitivity: float) -> None:
        s = max(0.1, min(1.0, float(sensitivity)))
        self.tracking_sensitivity = s
        min_cutoff = 0.65 + 1.25 * s
        beta = 0.02 + 0.14 * s
        self._fx.min_cutoff = min_cutoff
        self._fy.min_cutoff = min_cutoff
        self._fx.beta = beta
        self._fy.beta = beta

    def reset(self) -> None:
        self._fx.reset()
        self._fy.reset()
        self._sx = None
        self._sy = None
        self._last_palm = None

    def is_palm_steady(self, palm_center: tuple[float, float]) -> bool:
        """Return True when the palm itself is stationary (indicating pinch-aim rather than sweep)."""
        if self._last_palm is None:
            self._last_palm = palm_center
            return False
        delta = math.hypot(
            palm_center[0] - self._last_palm[0],
            palm_center[1] - self._last_palm[1],
        )
        self._last_palm = palm_center
        return delta < 0.018

    def update(
        self,
        raw_x: float,
        raw_y: float,
        *,
        mirror_x: bool = True,
        freeze_motion: bool = False,
        timestamp_s: float | None = None,
    ) -> tuple[float, float]:
        """Map raw camera landmark (0..1) through One-Euro filter into ergonomic space (0..1)."""
        if freeze_motion and self._sx is not None and self._sy is not None:
            return self._sx, self._sy

        x = (1.0 - raw_x) if mirror_x else raw_x
        y = raw_y

        span_x = max(0.2, self.x_max - self.x_min)
        span_y = max(0.2, self.y_max - self.y_min)
        nx = max(0.0, min(1.0, (x - self.x_min) / span_x))
        ny = max(0.0, min(1.0, (y - self.y_min) / span_y))

        ts = timestamp_s if timestamp_s is not None else time.monotonic()
        fx = max(0.0, min(1.0, self._fx.filter(nx, ts)))
        fy = max(0.0, min(1.0, self._fy.filter(ny, ts)))

        if self._sx is None or self._sy is None:
            self._sx, self._sy = fx, fy
            return fx, fy

        # Suppress sub-millimeter landmark jitter when holding still on a key
        if math.hypot(fx - self._sx, fy - self._sy) < self.MICRO_DEADBAND:
            return self._sx, self._sy

        self._sx, self._sy = fx, fy
        return fx, fy


class PinchStateMachine:
    """Detects exactly one keypress per intentional pinch using hysteresis, velocity, and debounce."""

    def __init__(
        self,
        pinch_sensitivity: float = 0.55,
        debounce_ms: int = 350,
    ) -> None:
        self.debounce_ms = max(100, int(debounce_ms))
        self.press_threshold = 0.33
        self.release_threshold = 0.47
        self.set_sensitivity(pinch_sensitivity)
        self.is_pinched: bool = False
        self._last_trigger_ms: int = -10_000
        self._prev_ratio: float | None = None

    def set_sensitivity(self, sensitivity: float) -> None:
        s = max(0.1, min(1.0, float(sensitivity)))
        self.press_threshold = 0.22 + 0.20 * s
        self.release_threshold = self.press_threshold + 0.14

    def set_debounce_ms(self, debounce_ms: int) -> None:
        self.debounce_ms = max(100, int(debounce_ms))

    def reset(self) -> None:
        self.is_pinched = False
        self._prev_ratio = None

    def pinch_progress(self, pinch_ratio: float) -> float:
        """Return normalized 0.0 (open) .. 1.0 (pinch press threshold reached) for UI feedback."""
        open_ref = self.release_threshold + 0.26
        if pinch_ratio >= open_ref:
            return 0.0
        if pinch_ratio <= self.press_threshold:
            return 1.0
        return max(0.0, min(1.0, (open_ref - pinch_ratio) / max(0.05, open_ref - self.press_threshold)))

    def in_pre_pinch_stabilize(self, pinch_ratio: float, *, palm_steady: bool = True) -> bool:
        """True when fingers are closing on a key while palm is steady; locks cursor against curl drift."""
        if self.is_pinched:
            return True
        if pinch_ratio <= (self.press_threshold + 0.09):
            return True
        if palm_steady and self._prev_ratio is not None:
            closing_vel = self._prev_ratio - pinch_ratio
            if pinch_ratio <= (self.press_threshold + 0.20) and closing_vel > 0.03:
                return True
        return False

    def update(self, pinch_ratio: float, timestamp_ms: int) -> bool:
        """Process a frame's pinch ratio. Returns True ONLY on a newly debounced pinch press."""
        self._prev_ratio = pinch_ratio
        if not self.is_pinched:
            if pinch_ratio <= self.press_threshold:
                self.is_pinched = True
                if (timestamp_ms - self._last_trigger_ms) >= self.debounce_ms:
                    self._last_trigger_ms = timestamp_ms
                    return True
            return False

        if pinch_ratio >= self.release_threshold:
            self.is_pinched = False
        return False


class GestureWorker(QThread):
    """Dedicated background worker thread for webcam capture and MediaPipe hand tracking."""

    tracking_updated = Signal(float, float, float, bool, bool)  # nx, ny, progress, pinched, detected
    pinch_triggered = Signal(float, float)  # norm_x, norm_y
    preview_frame_ready = Signal(QImage)
    status_changed = Signal(str)
    error_occurred = Signal(str)

    HAND_LOSS_TIMEOUT_MS = 350
    TARGET_LOOP_MS = 25  # ~40 Hz responsive tracking loop

    def __init__(
        self,
        camera_index: int = 0,
        tracking_sensitivity: float = 0.55,
        pinch_sensitivity: float = 0.55,
        debounce_ms: int = 350,
        emit_preview: bool = True,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.camera_index = camera_index
        self.emit_preview = emit_preview
        self._running = False

        self.smoother = CursorSmoother(tracking_sensitivity=tracking_sensitivity)
        self.pinch_sm = PinchStateMachine(
            pinch_sensitivity=pinch_sensitivity,
            debounce_ms=debounce_ms,
        )

    def update_tuning(
        self,
        *,
        tracking_sensitivity: float,
        pinch_sensitivity: float,
        debounce_ms: int,
        emit_preview: bool,
    ) -> None:
        """Update gesture sensitivity parameters safely during active tracking."""
        self.smoother.set_sensitivity(tracking_sensitivity)
        self.pinch_sm.set_sensitivity(pinch_sensitivity)
        self.pinch_sm.set_debounce_ms(debounce_ms)
        self.emit_preview = emit_preview

    def stop_worker(self) -> None:
        """Request clean loop exit and wait briefly for thread termination."""
        self._running = False
        self.wait(2500)

    def run(self) -> None:
        self._running = True
        camera = CameraManager()
        tracker: HandTracker | None = None
        last_hand_seen_ms = 0
        hand_lost_reported = False
        filtered_pinch_ratio: float | None = None

        try:
            self.status_changed.emit("Starting...")
            camera.open(self.camera_index)
            tracker = HandTracker()
            self.status_changed.emit("No hand")

            while self._running:
                loop_start = time.monotonic()
                frame = camera.read_frame()
                now_s = time.monotonic()
                now_ms = int(now_s * 1000)
                landmarks = tracker.process_bgr_frame(frame, now_ms)

                if landmarks is not None:
                    last_hand_seen_ms = now_ms
                    hand_lost_reported = False

                    # Light pinch ratio smoothing rejects single-frame landmark spikes
                    if filtered_pinch_ratio is None:
                        filtered_pinch_ratio = landmarks.pinch_ratio
                    else:
                        filtered_pinch_ratio = 0.80 * landmarks.pinch_ratio + 0.20 * filtered_pinch_ratio

                    palm_steady = self.smoother.is_palm_steady(landmarks.palm_center)
                    stabilize = self.pinch_sm.in_pre_pinch_stabilize(
                        filtered_pinch_ratio, palm_steady=palm_steady
                    )
                    nx, ny = self.smoother.update(
                        landmarks.index_tip[0],
                        landmarks.index_tip[1],
                        freeze_motion=stabilize,
                        timestamp_s=now_s,
                    )
                    progress = self.pinch_sm.pinch_progress(filtered_pinch_ratio)
                    triggered = self.pinch_sm.update(filtered_pinch_ratio, now_ms)

                    self.status_changed.emit("Tracking")
                    self.tracking_updated.emit(nx, ny, progress, self.pinch_sm.is_pinched, True)
                    if triggered:
                        self.pinch_triggered.emit(nx, ny)
                else:
                    if (now_ms - last_hand_seen_ms) >= self.HAND_LOSS_TIMEOUT_MS:
                        self.smoother.reset()
                        self.pinch_sm.reset()
                        filtered_pinch_ratio = None
                        if not hand_lost_reported:
                            hand_lost_reported = True
                            self.status_changed.emit("No hand")
                            self.tracking_updated.emit(0.0, 0.0, 0.0, False, False)

                if self.emit_preview:
                    qimg = self._build_preview_image(frame, landmarks, self.pinch_sm.is_pinched)
                    self.preview_frame_ready.emit(qimg)

                elapsed_ms = int((time.monotonic() - loop_start) * 1000)
                sleep_ms = max(2, self.TARGET_LOOP_MS - elapsed_ms)
                self.msleep(sleep_ms)

        except (CameraError, HandTrackerError) as exc:
            self.status_changed.emit("Error")
            self.error_occurred.emit(str(exc))
        except Exception as exc:
            self.status_changed.emit("Error")
            self.error_occurred.emit(f"Unexpected webcam tracking error: {exc}")
        finally:
            if tracker is not None:
                tracker.close()
            camera.release()
            self._running = False

    @staticmethod
    def _build_preview_image(
        frame_bgr,
        landmarks: HandLandmarksData | None,
        is_pinched: bool = False,
    ) -> QImage:
        """Render a compact mirrored thumbnail with minimal hand tracking guide lines."""
        mirrored = cv2.flip(frame_bgr, 1)
        thumb = cv2.resize(mirrored, (216, 134), interpolation=cv2.INTER_AREA)
        h, w, _ = thumb.shape

        # Ergonomic active-zone guide box matching CursorSmoother bounds
        cv2.rectangle(
            thumb,
            (int(0.15 * w), int(0.18 * h)),
            (int(0.85 * w), int(0.78 * h)),
            (110, 125, 150),
            1,
        )

        if landmarks is not None:
            pts = landmarks.points

            def to_px(idx: int) -> tuple[int, int]:
                return int((1.0 - pts[idx][0]) * w), int(pts[idx][1] * h)

            chains = ((0, 1, 2, 3, 4), (0, 5, 6, 7, 8), (5, 9, 13, 17, 0))
            for chain in chains:
                for a, b in zip(chain, chain[1:]):
                    cv2.line(thumb, to_px(a), to_px(b), (165, 195, 235), 1, cv2.LINE_AA)

            idx_pt = to_px(8)
            th_pt = to_px(4)
            pinch_color = (74, 222, 128) if is_pinched else (246, 150, 60)
            cv2.line(thumb, th_pt, idx_pt, pinch_color, 1, cv2.LINE_AA)
            cv2.circle(thumb, th_pt, 3, (220, 220, 220), -1, cv2.LINE_AA)
            cv2.circle(thumb, idx_pt, 5, pinch_color, -1, cv2.LINE_AA)

        rgb = cv2.cvtColor(thumb, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        return qimg.copy()
