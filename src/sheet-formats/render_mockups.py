"""Design-review mockups for candidate answer-sheet formats. Not the real generator
(that will be ReportLab-based, in src/snapgrade, once we lock the format) — this just
renders quick PNGs so we can eyeball field placement before committing to a layout.

Run: uv run python src/sheet-formats/render_mockups.py
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from enum import StrEnum
from io import BytesIO
from pathlib import Path

import barcode as barcode_lib
import qrcode
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).parent
FONT_DIR = Path("/System/Library/Fonts/Supplemental")

PAGE_W, PAGE_H = 1240, 1754  # A4 @ 150dpi
MARGIN = 70
INK = (26, 26, 26)
MUTED = (110, 110, 110)
LINE = (60, 60, 60)
BOX_BORDER = (180, 180, 180)
BOX_FILL = (247, 247, 245)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size)


F_SCHOOL = font("Arial Bold.ttf", 34)
F_EXAM = font("Arial.ttf", 24)
F_LABEL = font("Arial Bold.ttf", 15)
F_BODY = font("Arial.ttf", 17)
F_MONO = font("Courier New.ttf", 15)
F_MONO_SM = font("Courier New.ttf", 13)
F_OPTION = font("Arial Bold.ttf", 14)
F_QNUM = font("Arial.ttf", 15)
F_LEGEND = font("Arial.ttf", 14)


class SheetType(StrEnum):
    STANDARD = "standard"
    COMPACT = "compact"

    @property
    def label(self) -> str:
        # No fixed column count in the name — columns are always derived from the
        # question/option counts (see compute_columns), never a hand-picked value.
        return {
            SheetType.STANDARD: "Standard",
            SheetType.COMPACT: "Compact",
        }[self]


class Mode(StrEnum):
    ANONYMOUS = "anonymous"
    ROSTER = "roster"


class MarkKind(StrEnum):
    CORRECT = "correct"
    AVOID_PARTIAL = "avoid_partial"
    AVOID_CROSS = "avoid_cross"


@dataclass(frozen=True)
class SheetSpec:
    sheet_type: SheetType
    num_questions: int
    num_options: int


@dataclass(frozen=True)
class IdentitySpec:
    """`code` is the identity value carried by the barcode — a sequential number
    (Anonymous, counting up from a user-chosen start) or the student ID (Roster)."""

    mode: Mode
    code: str
    name: str = ""
    student_id: str = ""
    student_class: str = ""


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


def wrap_text(
    draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_width: int
) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=fnt) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_header(
    draw: ImageDraw.ImageDraw, img: Image.Image, spec: SheetSpec, identity: IdentitySpec
) -> int:
    school_text = "Northfield Community College"
    exam_text = "Mathematics — End of Term Assessment"

    draw.text((MARGIN, MARGIN), school_text, font=F_SCHOOL, fill=INK)
    draw.text((MARGIN, MARGIN + 44), exam_text, font=F_EXAM, fill=MUTED)

    # Barcode — identity only (sequential Anonymous count or Roster student ID) — top
    # right of the header. The QR (sheet metadata) lives separately, bottom-right of
    # the whole page — see draw_footer_zone.
    bar_h = 120
    bar_img = make_barcode(identity.code)
    bar_w = int(bar_img.width * (bar_h / bar_img.height) * 2.4)
    bar_img = bar_img.resize((bar_w, bar_h))
    bar_x = PAGE_W - MARGIN - bar_w
    bar_y = MARGIN
    img.paste(bar_img, (bar_x, bar_y))

    header_bottom = MARGIN + 44 + 32 + 30
    header_bottom = max(header_bottom, bar_y + bar_h + 20)
    draw.line(
        [(MARGIN, header_bottom), (PAGE_W - MARGIN, header_bottom)], fill=LINE, width=2
    )
    return header_bottom + 22


def draw_instructions(draw: ImageDraw.ImageDraw, top: int, spec: SheetSpec) -> int:
    text = (
        f"Answer all {spec.num_questions} questions. For each question, fully darken the "
        "bubble for the one correct option using a soft (HB/2B) pencil or black pen. Do "
        "not fold this sheet."
    )
    box_left, box_right = MARGIN, PAGE_W - MARGIN
    pad = 14
    lines = wrap_text(draw, text, F_BODY, box_right - box_left - 2 * pad)
    line_h = 24
    box_h = pad * 2 + line_h * len(lines)

    draw.rounded_rectangle(
        [box_left, top, box_right, top + box_h],
        radius=8,
        outline=BOX_BORDER,
        fill=BOX_FILL,
    )
    for i, line in enumerate(lines):
        draw.text((box_left + pad, top + pad + i * line_h), line, font=F_BODY, fill=INK)

    return top + box_h + 22


def draw_identity_block(
    draw: ImageDraw.ImageDraw, top: int, identity: IdentitySpec
) -> int:
    if identity.mode is not Mode.ROSTER:
        return top

    box_left, box_right = MARGIN, PAGE_W - MARGIN
    box_h = 64
    draw.rounded_rectangle(
        [box_left, top, box_right, top + box_h],
        radius=8,
        outline=BOX_BORDER,
        fill=(255, 255, 255),
    )

    fields = [
        ("NAME", identity.name),
        ("STUDENT ID", identity.student_id),
        ("CLASS", identity.student_class),
    ]
    col_w = (box_right - box_left) / len(fields)
    for i, (label, value) in enumerate(fields):
        fx = box_left + i * col_w + 20
        draw.text((fx, top + 12), label, font=F_LABEL, fill=MUTED)
        draw.text((fx, top + 32), value, font=F_EXAM, fill=INK)
        if i > 0:
            draw.line(
                [
                    (box_left + i * col_w, top + 10),
                    (box_left + i * col_w, top + box_h - 10),
                ],
                fill=BOX_BORDER,
                width=1,
            )

    return top + box_h + 22


def draw_legend(draw: ImageDraw.ImageDraw, top: int) -> int:
    items = [
        (MarkKind.CORRECT, "Fill completely"),
        (MarkKind.AVOID_PARTIAL, "Avoid: partial"),
        (MarkKind.AVOID_CROSS, "Avoid: crossed"),
    ]
    x = MARGIN
    r = 9
    cy = top + r + 2

    def bubble(cx: int, kind: MarkKind) -> None:
        bbox = [cx - r, cy - r, cx + r, cy + r]
        if kind is MarkKind.CORRECT:
            draw.ellipse(bbox, outline=INK, width=2, fill=(20, 20, 20))
        elif kind is MarkKind.AVOID_PARTIAL:
            draw.ellipse(bbox, outline=INK, width=2)
            draw.pieslice(bbox, start=200, end=340, fill=(20, 20, 20))
        else:
            draw.ellipse(bbox, outline=INK, width=2)
            draw.line([(cx - r, cy - r), (cx + r, cy + r)], fill=(20, 20, 20), width=2)
            draw.line([(cx - r, cy + r), (cx + r, cy - r)], fill=(20, 20, 20), width=2)

    for kind, caption in items:
        bubble(x + r, kind)
        draw.text((x + 2 * r + 10, top - 3), caption, font=F_LEGEND, fill=MUTED)
        x += 2 * r + 10 + draw.textlength(caption, font=F_LEGEND) + 34

    return top + 2 * r + 20


GRID_R = 11
GRID_NUM_COL_W = 40
GRID_BUBBLE_GAP = 42
GRID_ROW_PAD_RIGHT = 20
GRID_COL_GAP = 60
GRID_HEADER_H = 30
GRID_ROW_H = 28
"""Fixed row height — a bubble can't shrink below a fillable/readable size just because
a sheet has more questions, so unlike an earlier draft this is never computed/shrunk."""


class SheetTooDenseError(ValueError):
    """Raised when a question/option count can't fit this sheet format at all, even at
    the maximum column count — mirrors the reference generator's hard validation
    instead of silently cramming illegible rows onto the page."""


def block_width(num_options: int) -> int:
    return GRID_NUM_COL_W + num_options * GRID_BUBBLE_GAP + GRID_ROW_PAD_RIGHT


def compute_grid_layout(
    num_questions: int, num_options: int, available_w: float, available_h: float
) -> tuple[int, int]:
    """Rows and columns both *accrue to* (are derived from) the question/option
    counts — never a hand-picked column count. Mirrors the reference sheet generator's
    approach: a fixed physical row height, a column count derived from how many rows of
    that fixed height fit the available height, capped by how many columns physically
    fit the page width for this option count. If even the max column count can't fit
    every question, this raises rather than shrinking bubbles below a usable size."""
    max_columns = max(
        1,
        int((available_w + GRID_COL_GAP) // (block_width(num_options) + GRID_COL_GAP)),
    )
    max_rows_per_column = max(1, int((available_h - GRID_HEADER_H) // GRID_ROW_H))

    columns = math.ceil(num_questions / max_rows_per_column)
    if columns > max_columns:
        raise SheetTooDenseError(
            f"{num_questions} questions at {num_options} options don't fit this sheet "
            f"format: max is {max_columns * max_rows_per_column} questions "
            f"({max_columns} columns x {max_rows_per_column} rows)."
        )

    rows_per_col = math.ceil(num_questions / columns)
    return columns, rows_per_col


def draw_bubble_grid(
    draw: ImageDraw.ImageDraw, top: int, bottom: int, spec: SheetSpec
) -> None:
    box_left, box_right = MARGIN, PAGE_W - MARGIN
    draw.rounded_rectangle(
        [box_left, top, box_right, bottom], radius=10, outline=BOX_BORDER, width=2
    )

    inner_pad = 28
    content_left = box_left + inner_pad
    content_right = box_right - inner_pad
    content_top = top + inner_pad
    content_bottom = bottom - inner_pad

    columns, rows_per_col = compute_grid_layout(
        spec.num_questions,
        spec.num_options,
        content_right - content_left,
        content_bottom - content_top,
    )

    option_letters = [chr(ord("A") + i) for i in range(spec.num_options)]
    r = GRID_R
    num_col_w = GRID_NUM_COL_W
    bubble_gap = GRID_BUBBLE_GAP
    row_pad_right = GRID_ROW_PAD_RIGHT
    col_gap = GRID_COL_GAP
    header_h = GRID_HEADER_H
    row_h = GRID_ROW_H

    block_w = block_width(spec.num_options)
    start_x = content_left

    q = 1
    for c in range(columns):
        col_x = start_x + c * (block_w + col_gap)

        # Option-letter header for this column block.
        for i, letter in enumerate(option_letters):
            lx = col_x + num_col_w + i * bubble_gap
            draw.text((lx - 5, content_top), letter, font=F_OPTION, fill=MUTED)

        row_y = content_top + header_h
        for row_index in range(rows_per_col):
            if q > spec.num_questions:
                break
            if row_index % 2 == 1:
                draw.rectangle(
                    [
                        col_x - 8,
                        row_y,
                        col_x + block_w - row_pad_right + 8,
                        row_y + row_h,
                    ],
                    fill=(249, 249, 247),
                )
            draw.text((col_x, row_y + row_h / 2 - 9), f"{q}.", font=F_QNUM, fill=INK)
            for i in range(spec.num_options):
                cx = col_x + num_col_w + i * bubble_gap + r
                cy = row_y + row_h / 2
                draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=2)
            row_y += row_h
            q += 1


FOOTER_ZONE_H = 130


def draw_footer_zone(
    draw: ImageDraw.ImageDraw, img: Image.Image, spec: SheetSpec, identity: IdentitySpec
) -> None:
    # QR — sheet metadata (type/question count/option count) so grading can validate
    # the expected grid shape before it ever looks at bubble pixels. Bottom-right of
    # the whole page, independent of the identity barcode up in the header.
    metadata = json.dumps(
        {
            "type": spec.sheet_type,
            "q": spec.num_questions,
            "opt": spec.num_options,
        }
    )
    qr_size = 100
    qr_img = make_qr(metadata).resize((qr_size, qr_size))
    qr_x = PAGE_W - MARGIN - qr_size
    qr_y = PAGE_H - MARGIN - qr_size
    img.paste(qr_img, (qr_x, qr_y))

    text_lines = [
        f"Sheet ID: {identity.code}",
        f"Format: {spec.sheet_type.label}    ·    Page 1/1",
    ]
    text_y = qr_y + qr_size / 2 - (len(text_lines) * 18) / 2
    for line in text_lines:
        draw.text((MARGIN, text_y), line, font=F_MONO_SM, fill=MUTED)
        text_y += 18


def render(spec: SheetSpec, identity: IdentitySpec) -> Image.Image:
    img = Image.new("RGB", (PAGE_W, PAGE_H), "white")
    draw = ImageDraw.Draw(img)

    y = draw_header(draw, img, spec, identity)
    y = draw_instructions(draw, y, spec)
    y = draw_identity_block(draw, y, identity)
    y = draw_legend(draw, y)
    draw_bubble_grid(draw, y + 10, PAGE_H - MARGIN - FOOTER_ZONE_H, spec)
    draw_footer_zone(draw, img, spec, identity)

    return img


SPECS = [
    SheetSpec(SheetType.STANDARD, num_questions=35, num_options=4),
    SheetSpec(SheetType.COMPACT, num_questions=35 * 8, num_options=4),
]

IDENTITIES = {
    # Anonymous: a sequential count starting from a user-chosen number at generation
    # time (not a random ID) — this is sheet #4 of a batch started at 1001.
    Mode.ANONYMOUS: IdentitySpec(mode=Mode.ANONYMOUS, code="1004"),
    Mode.ROSTER: IdentitySpec(
        mode=Mode.ROSTER,
        code="20231041",
        name="Amara N. Chukwu",
        student_id="20231041",
        student_class="Grade 10 — A",
    ),
}


def main() -> None:
    for spec in SPECS:
        for mode, identity in IDENTITIES.items():
            try:
                img = render(spec, identity)
            except SheetTooDenseError as error:
                print(f"skipped {spec.sheet_type}-{mode}: {error}")
                continue
            out_path = OUT_DIR / f"{spec.sheet_type}-{mode}.png"
            img.save(out_path)
            print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
