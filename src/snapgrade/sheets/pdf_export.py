"""Wraps rendered sheet image(s) into a print-ready PDF. `SheetMockupRenderer` already
produces the exact, pixel-perfect layout — the PDF's only job is to be a printable
container for it, drawn once (or once per page) at real A4 size."""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def save_as_pdf(image: Image.Image, path: Path | str) -> None:
    save_all_as_pdf([image], path)


def save_all_as_pdf(images: list[Image.Image], path: Path | str) -> None:
    """Writes every image as its own full-A4 page, in order, into one PDF — e.g. a
    whole batch of sheets combined into a single print job."""
    pdf = canvas.Canvas(str(path), pagesize=A4)
    for index, image in enumerate(images):
        if index > 0:
            pdf.showPage()
        pdf.drawInlineImage(image, 0, 0, width=A4[0], height=A4[1])
    pdf.save()
