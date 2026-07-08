"""Image preprocessing before grading.

This pass is a documented no-op: `SheetGrader` assumes the input is already the exact,
unrotated page at `SheetGeometry`'s canvas size — true for a rendered PNG fixture like
debug-marks.png, not yet true for a real phone photo or scan. Real deskew (Canny edges
+ Hough line transform to find and correct rotation) and sheet-boundary detection
(adaptive threshold + morphological cleanup + contour extraction to crop to the actual
page within the frame) are the next iteration, once this core pipeline is validated —
see notes/002-sheet-geometry-and-grading.md.
"""

from __future__ import annotations

import numpy as np


class ImagePreprocessor:
    def prepare(self, image: np.ndarray) -> np.ndarray:
        """No-op for now — returns `image` unchanged."""
        return image
