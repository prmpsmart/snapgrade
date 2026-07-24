"""Loads the "scanned sheets" a Grade run points at — either a folder of image files or
a single multi-page PDF — into the per-page RGB arrays `SheetGrader.grade()` expects."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image

from snapgrade.sheets import SheetGeometry

# `SheetGeometry.PAGE_W/PAGE_H` is "A4 @ 150dpi" — rasterizing at that same DPI and then
# forcing the exact pixel size (rounding can land a page at e.g. 1241 instead of 1240
# wide) keeps every bubble at the exact coordinates SheetGeometry expects, without
# needing the still-deferred real deskew/alignment preprocessing.
_RENDER_DPI = 150
_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


class ScanSourceError(ValueError):
    """Raised when a scan source path is missing, empty, or not a supported folder of
    images / single PDF — caught before grading starts, not partway through a batch."""


def load_scan_images(path: Path | str) -> list[np.ndarray]:
    path = Path(path)
    if not path.exists():
        raise ScanSourceError(f"{path} does not exist.")

    if path.is_dir():
        return _load_image_folder(path)
    if path.suffix.lower() == ".pdf":
        return _load_pdf(path)
    raise ScanSourceError(
        f"{path}: expected a folder of images or a single PDF, not {path.suffix!r}."
    )


def _load_image_folder(path: Path) -> list[np.ndarray]:
    files = sorted(p for p in path.iterdir() if p.suffix.lower() in _IMAGE_SUFFIXES)
    if not files:
        raise ScanSourceError(f"{path}: no image files found.")
    return [np.array(Image.open(file).convert("RGB")) for file in files]


def _load_pdf(path: Path) -> list[np.ndarray]:
    pdf = pdfium.PdfDocument(str(path))
    if len(pdf) == 0:
        raise ScanSourceError(f"{path}: PDF has no pages.")

    images = []
    for page in pdf:
        bitmap = page.render(scale=_RENDER_DPI / 72)
        image = bitmap.to_pil().convert("RGB")
        if image.size != (SheetGeometry.PAGE_W, SheetGeometry.PAGE_H):
            image = image.resize((SheetGeometry.PAGE_W, SheetGeometry.PAGE_H))
        images.append(np.array(image))
    return images
