"""Builds print-ready PDFs from the rendered sheet PNGs in images/: one PDF per
sheet, plus one combined PDF with every sheet as its own page — via
snapgrade.sheets.pdf_export, directly on the already-rendered images (no
re-rendering). Idempotent: moves any stray PNGs still sitting at the top level into
images/ first, so re-running after a fresh render_mockups.py pass is safe too.

Run: uv run python src/sheet-formats/export_pdfs.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from snapgrade.sheets import save_all_as_pdf, save_as_pdf

ROOT = Path(__file__).parent
IMAGES_DIR = ROOT / "images"
PDFS_DIR = ROOT / "pdfs"

COMBINED_NAME = "combined.pdf"


def main() -> None:
    IMAGES_DIR.mkdir(exist_ok=True)
    PDFS_DIR.mkdir(exist_ok=True)

    for stray_png in sorted(ROOT.glob("*.png")):
        target = IMAGES_DIR / stray_png.name
        stray_png.rename(target)
        print(f"moved {stray_png.name} -> images/")

    image_paths = sorted(IMAGES_DIR.glob("*.png"))
    if not image_paths:
        print("no images found in images/ — nothing to export")
        return

    images: list[Image.Image] = []
    for image_path in image_paths:
        image = Image.open(image_path).convert("RGB")
        images.append(image)

        pdf_path = PDFS_DIR / f"{image_path.stem}.pdf"
        save_as_pdf(image, pdf_path)
        print(f"wrote {pdf_path}")

    combined_path = PDFS_DIR / COMBINED_NAME
    save_all_as_pdf(images, combined_path)
    print(f"wrote {combined_path} ({len(images)} pages)")


if __name__ == "__main__":
    main()
