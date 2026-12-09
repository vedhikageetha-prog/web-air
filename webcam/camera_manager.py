"""OpenCV camera lifecycle management and friendly error handling."""

from __future__ import annotations

import platform
from typing import Any

import cv2


class CameraError(Exception):
    """Base error for webcam access issues."""


class CameraUnavailableError(CameraError):
    """Raised when no camera device is available at the selected index."""


class CameraAccessError(CameraError):
    """Raised when camera permission is denied, already in use, or disconnected."""


class CameraManager:
    """Safely opens, reads from, enumerates, and releases webcam devices."""

    def __init__(self, capture_factory: Any = None) -> None:
        self._capture_factory = capture_factory or cv2.VideoCapture
        self._cap: Any = None
        self.camera_index: int = 0

    @property
    def is_opened(self) -> bool:
        return self._cap is not None and bool(self._cap.isOpened())

    def open(self, camera_index: int = 0) -> None:
        """Open the requested camera index and validate a readable video stream."""
        self.release()
        self.camera_index = camera_index

        cap = None
        if platform.system() == "Windows" and self._capture_factory is cv2.VideoCapture:
            cap = self._capture_factory(camera_index, cv2.CAP_DSHOW)
            if not cap or not cap.isOpened():
                if cap is not None:
                    cap.release()
                cap = self._capture_factory(camera_index)
        else:
            cap = self._capture_factory(camera_index)

        if cap is None or not cap.isOpened():
            if cap is not None:
                cap.release()
            raise CameraUnavailableError(
                f"Camera #{camera_index} could not be opened. Check that a webcam is connected, "
                "not used by another application, and camera access is allowed in OS privacy settings."
            )

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        ok, frame = cap.read()
        if not ok or frame is None:
            cap.release()
            raise CameraAccessError(
                f"Camera #{camera_index} opened but did not deliver video frames. "
                "It may be locked by another application or missing camera permissions."
            )

        self._cap = cap

    def read_frame(self):
        """Read one BGR frame from the active camera. Raises CameraAccessError on disconnect."""
        if not self.is_opened:
            raise CameraAccessError("Camera is not active.")
        ok, frame = self._cap.read()
        if not ok or frame is None:
            raise CameraAccessError("Camera stream disconnected or stopped delivering frames.")
        return frame

    def release(self) -> None:
        """Release camera hardware immediately."""
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None

    @staticmethod
    def list_available_cameras(max_index: int = 4) -> list[tuple[int, str]]:
        """Probe indices 0..max_index for readable cameras (called on user request in Settings)."""
        found: list[tuple[int, str]] = []
        is_win = platform.system() == "Windows"
        for idx in range(max_index + 1):
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW) if is_win else cv2.VideoCapture(idx)
            try:
                if cap is not None and cap.isOpened():
                    found.append((idx, f"Camera {idx}"))
            finally:
                if cap is not None:
                    cap.release()
        if not found:
            found.append((0, "Default Camera (0)"))
        return found
