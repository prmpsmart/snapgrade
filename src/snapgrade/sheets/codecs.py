"""QR/barcode image generation for the sheet renderer. Decoding (the grading side) is
a separate concern — see `snapgrade.grading.codes`."""

from __future__ import annotations

from io import BytesIO

import barcode as barcode_lib
import qrcode
from barcode.writer import ImageWriter
from PIL import Image


def make_qr(data: str, box_size: int = 4) -> Image.Image:
    qr = qrcode.QRCode(border=1, box_size=box_size)
    qr.add_data(data)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def make_barcode(value: str) -> Image.Image:
    code128 = barcode_lib.get_barcode_class("code128")
    writer = ImageWriter()
    writer.set_options(
        {
            "module_height": 12.0,
            "module_width": 0.5,
            "quiet_zone": 2.0,
            "font_size": 11,
            "text_distance": 4.0,
        }
    )
    buf = BytesIO()
    code128(value, writer=writer).write(buf)
    return Image.open(buf).convert("RGB")
