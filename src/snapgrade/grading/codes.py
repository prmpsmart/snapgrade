"""Decodes the identity barcode and metadata QR from known regions of the page — crops
first (using SheetGeometry's fixed, spec-independent regions) rather than scanning the
whole image, since we already know exactly where these two codes are."""

from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np
from pyzbar.pyzbar import decode as zbar_decode

from snapgrade.sheets import Box, Mode, SheetGeometry, SheetSpec, SheetType


class CodeDecodeError(ValueError):
    """Raised when the identity barcode or metadata QR can't be decoded — the sheet
    should be flagged for manual review, never guessed at."""


@dataclass(frozen=True)
class SheetMetadata:
    sheet_type: SheetType
    mode: Mode
    num_questions: int
    num_options: int

    def to_spec(self) -> SheetSpec:
        return SheetSpec(self.sheet_type, self.num_questions, self.num_options)


class CodeReader:
    def read_identity(self, image: np.ndarray) -> str:
        crop = self._crop(image, SheetGeometry.barcode_region())
        results = zbar_decode(crop)
        if not results:
            raise CodeDecodeError("could not decode the identity barcode")
        return results[0].data.decode("utf-8")

    def read_metadata(self, image: np.ndarray) -> SheetMetadata:
        crop = self._crop(image, SheetGeometry.qr_box())
        results = zbar_decode(crop)
        if not results:
            raise CodeDecodeError("could not decode the metadata QR")

        payload = json.loads(results[0].data.decode("utf-8"))
        try:
            return SheetMetadata(
                sheet_type=SheetType(payload["type"]),
                mode=Mode(payload["mode"]),
                num_questions=int(payload["q"]),
                num_options=int(payload["opt"]),
            )
        except (KeyError, ValueError) as error:
            raise CodeDecodeError(f"metadata QR payload is malformed: {payload!r}") from error

    @staticmethod
    def _crop(image: np.ndarray, box: Box) -> np.ndarray:
        return image[int(box.top) : int(box.bottom), int(box.left) : int(box.right)]
