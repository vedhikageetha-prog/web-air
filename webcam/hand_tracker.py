"""Offline MediaPipe HandLandmarker wrapper for fingertip and pinch geometry extraction."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision


DEFAULT_MODEL_PATH = Path(__file__).resolve().parent.parent / "resources" / "models" / "hand_landmarker.task"


class HandTrackerError(Exception):
    """Raised when MediaPipe hand tracking model cannot initialize."""


@dataclass(frozen=True)
class HandLandmarksData:
    """Normalized hand landmarks and scale-invariant pinch metric for a frame."""

    index_tip: tuple[float, float]
    thumb_tip: tuple[float, float]
    palm_center: tuple[float, float]
    hand_scale: float
    pinch_ratio: float
    points: tuple[tuple[float, float], ...]


class HandTracker:
    """Detects single-hand landmarks offline using MediaPipe Tasks HandLandmarker."""

    def __init__(self, model_path: Path | None = None) -> None:
        self.model_path = model_path or DEFAULT_MODEL_PATH
        if not self.model_path.exists():
            raise HandTrackerError(
                f"Hand tracking model file not found at '{self.model_path}'. "
                "Please run setup or restore resources/models/hand_landmarker.task."
            )

        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(self.model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.55,
            min_hand_presence_confidence=0.55,
            min_tracking_confidence=0.55,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self._last_timestamp_ms: int = 0

    def process_bgr_frame(self, frame_bgr, timestamp_ms: int) -> HandLandmarksData | None:
        """Analyze one BGR OpenCV frame and extract normalized finger/pinch metrics."""
        if timestamp_ms <= self._last_timestamp_ms:
            timestamp_ms = self._last_timestamp_ms + 1
        self._last_timestamp_ms = timestamp_ms

        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(mp_image, timestamp_ms)

        if not result.hand_landmarks:
            return None

        lm = result.hand_landmarks[0]
        if len(lm) < 21:
            return None

        wrist = lm[0]
        thumb_tip = lm[4]
        index_mcp = lm[5]
        index_tip = lm[8]
        middle_mcp = lm[9]
        pinky_mcp = lm[17]

        palm_length = math.hypot(middle_mcp.x - wrist.x, middle_mcp.y - wrist.y)
        palm_width = math.hypot(pinky_mcp.x - index_mcp.x, pinky_mcp.y - index_mcp.y)
        hand_scale = max(0.04, palm_length, palm_width * 1.25)
        pinch_dist = math.hypot(thumb_tip.x - index_tip.x, thumb_tip.y - index_tip.y)
        pinch_ratio = pinch_dist / hand_scale
        palm_center = (
            (wrist.x + index_mcp.x + pinky_mcp.x) / 3.0,
            (wrist.y + index_mcp.y + pinky_mcp.y) / 3.0,
        )

        points = tuple((pt.x, pt.y) for pt in lm)
        return HandLandmarksData(
            index_tip=(index_tip.x, index_tip.y),
            thumb_tip=(thumb_tip.x, thumb_tip.y),
            palm_center=palm_center,
            hand_scale=hand_scale,
            pinch_ratio=pinch_ratio,
            points=points,
        )

    def close(self) -> None:
        """Release MediaPipe native landmarker resources."""
        if self._landmarker is not None:
            try:
                self._landmarker.close()
            except Exception:
                pass
            self._landmarker = None
