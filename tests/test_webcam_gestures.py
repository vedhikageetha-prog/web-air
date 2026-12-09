"""Tests for webcam gesture pipeline: pinch debounce, hysteresis, smoothing, thread responsiveness, cleanup."""

from __future__ import annotations

import numpy as np
from PySide6.QtTest import QTest

from webcam.camera_manager import CameraManager, CameraUnavailableError
from webcam.gesture_controller import CursorSmoother, GestureWorker, PinchStateMachine
from webcam.hand_tracker import HandLandmarksData, HandTracker


def test_pinch_state_machine_registers_one_keypress_per_pinch() -> None:
    sm = PinchStateMachine(pinch_sensitivity=0.5, debounce_ms=300)

    # Open hand
    assert sm.update(0.80, 1000) is False
    assert sm.pinch_progress(0.80) == 0.0
    # Pre-pinch stabilization window activates right before pinch triggers
    assert sm.in_pre_pinch_stabilize(sm.press_threshold + 0.03) is True
    # Pinch down triggers ONCE
    assert sm.update(0.25, 1100) is True
    assert sm.pinch_progress(0.25) == 1.0
    # Holding pinch across subsequent frames MUST NOT repeat
    assert sm.update(0.20, 1200) is False
    assert sm.update(0.24, 1500) is False
    assert sm.update(0.35, 1700) is False  # Inside hysteresis band (below release threshold)

    # Release open above release_threshold
    assert sm.update(0.65, 1800) is False
    # Re-pinch too fast inside 300ms debounce from 1100 -> wait, 1850-1100=750 so test rapid bounce:
    assert sm.update(0.22, 1850) is True  # Valid after 750ms
    assert sm.update(0.65, 1900) is False  # Quick release
    assert sm.update(0.22, 1980) is False  # Inside 300ms debounce since 1850 -> ignored!


def test_cursor_smoother_reduces_jitter_and_mirrors() -> None:
    smoother = CursorSmoother(tracking_sensitivity=0.5)
    t = 1.0
    x1, y1 = smoother.update(0.2, 0.5, timestamp_s=t)  # mirrored -> high x
    assert x1 > 0.7

    # Micro-jitter below deadband should stay completely steady
    xj, yj = smoother.update(0.2005, 0.5005, timestamp_s=t + 0.03)
    assert (xj, yj) == (x1, y1)

    # Large intentional sweep catches up smoothly
    x2, y2 = smoother.update(0.8, 0.5, timestamp_s=t + 0.06)
    assert x2 < x1

    # Palm-steady pinch lock freezes motion completely
    x_locked, y_locked = smoother.update(0.65, 0.65, freeze_motion=True, timestamp_s=t + 0.09)
    assert (x_locked, y_locked) == (x2, y2)


def test_camera_unavailable_raises_friendly_error() -> None:
    class BrokenCap:
        def isOpened(self): return False
        def release(self): pass

    mgr = CameraManager(capture_factory=lambda *_args: BrokenCap())
    try:
        mgr.open(0)
        assert False, "Expected CameraUnavailableError"
    except CameraUnavailableError as exc:
        assert "Camera #0" in str(exc)


def test_hand_tracker_initializes_offline_and_handles_blank_frame() -> None:
    tracker = HandTracker()
    blank = np.zeros((240, 320, 3), dtype=np.uint8)
    result = tracker.process_bgr_frame(blank, 100)
    tracker.close()
    assert result is None


def test_gesture_worker_background_thread_and_resource_release(qapp, window_factory, monkeypatch) -> None:
    win = window_factory()
    release_calls = {"camera": 0, "tracker": 0}
    frame_counter = {"n": 0}

    class FakeCameraManager:
        def open(self, _idx: int) -> None:
            pass

        def read_frame(self):
            frame_counter["n"] += 1
            return np.zeros((240, 320, 3), dtype=np.uint8)

        def release(self) -> None:
            release_calls["camera"] += 1

    class FakeHandTracker:
        def process_bgr_frame(self, _frame, _ts: int):
            # Feed open -> pinch -> held -> open sequence to simulate real hand
            n = frame_counter["n"]
            ratio = 0.22 if 3 <= n <= 7 else 0.75
            # Center of virtual keyboard (around 'G'/'H' area)
            return HandLandmarksData(
                index_tip=(0.50, 0.50),
                thumb_tip=(0.52, 0.52),
                palm_center=(0.50, 0.55),
                hand_scale=0.25,
                pinch_ratio=ratio,
                points=tuple((0.5, 0.5) for _ in range(21)),
            )

        def close(self) -> None:
            release_calls["tracker"] += 1

    monkeypatch.setattr("webcam.gesture_controller.CameraManager", FakeCameraManager)
    monkeypatch.setattr("webcam.gesture_controller.HandTracker", FakeHandTracker)

    started = win.start_webcam(skip_permission_prompt=True)
    assert started is True
    assert win._webcam_enabled is True

    # Keep UI responsive while background thread processes frames
    for _ in range(15):
        qapp.processEvents()
        QTest.qWait(25)

    # Confirm physical typing still works concurrently without UI freeze
    QTest.keyClicks(win.editor, "!")
    qapp.processEvents()
    assert "!" in win.editor.toPlainText()
    assert len(win.editor.toPlainText()) >= 2  # At least 1 pinched virtual key + "!"

    # Stop webcam and verify worker thread & resources released cleanly
    win.stop_webcam()
    qapp.processEvents()
    assert win._webcam_enabled is False
    assert win._gesture_worker is None
    assert release_calls["camera"] == 1
    assert release_calls["tracker"] == 1
