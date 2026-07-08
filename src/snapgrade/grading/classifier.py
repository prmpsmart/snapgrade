"""Classifies whether a bubble is filled by ink-fill ratio, not a flat pixel count —
tolerant of scan lighting/exposure variance, and distinguishes a genuine fill from a
stray mark. Works in HSV, thresholding the value (brightness) channel: dark pixels
within the bubble's circle count as ink."""

from __future__ import annotations

import cv2
import numpy as np

from snapgrade.sheets import BubblePosition


class BubbleClassifier:
    def __init__(self, fill_threshold: float = 0.8, dark_value_max: int = 120) -> None:
        """`fill_threshold`: the ink-ratio at/above which a bubble counts as filled —
        an intentionally high bar (80%) so only a genuinely, deliberately filled
        bubble is recognized as selected. Calibrated against debug-marks.png: empty
        ~0.22, a crossed-out mark ~0.42 (the X's ink is more than it looks), a partial
        fill ~0.53, a full fill ~1.00 — 0.8 sits well clear of crossed/partial marks
        (neither of which is a real answer) while still catching an actual fill.
        `dark_value_max`: the HSV value (brightness) below which a pixel counts as
        ink — see notes/002-sheet-geometry-and-grading.md for the full calibration."""
        self.fill_threshold = fill_threshold
        self.dark_value_max = dark_value_max

    def ink_ratio(self, image: np.ndarray, bubble: BubblePosition) -> float:
        cx, cy = bubble.center
        r = int(round(bubble.radius))
        x0, y0 = int(round(cx)) - r, int(round(cy)) - r
        roi = image[y0 : y0 + 2 * r, x0 : x0 + 2 * r]
        if roi.size == 0:
            return 0.0

        hsv = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV)
        value_channel = hsv[:, :, 2]

        mask = np.zeros(value_channel.shape[:2], dtype=np.uint8)
        cv2.circle(mask, (r, r), r, 255, thickness=-1)

        circle = mask == 255
        total = int(circle.sum())
        if total == 0:
            return 0.0

        dark = (value_channel < self.dark_value_max) & circle
        return float(dark.sum()) / total

    def is_filled(self, image: np.ndarray, bubble: BubblePosition) -> bool:
        return self.ink_ratio(image, bubble) >= self.fill_threshold
