"""Single source of truth for where everything sits on a sheet, in pixels.

`SheetGeometry` is a pure function of `(SheetSpec, Mode)` — no image, no drawing. The
mockup renderer builds one to know where to draw; the grader reconstructs the exact
same one (from the QR-decoded spec/mode) to know where to look. Neither side guesses
the other's layout — they compute it identically, from the same code.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from PIL import ImageFont

from .enums import Mode, OptionLetter
from .specs import SheetSpec, SheetTooDenseError

FONT_DIR = Path("/System/Library/Fonts/Supplemental")


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size)


F_SCHOOL = _font("Arial Bold.ttf", 34)
F_EXAM = _font("Arial.ttf", 24)
F_LABEL = _font("Arial Bold.ttf", 15)
F_BODY = _font("Arial.ttf", 17)
F_MONO = _font("Courier New.ttf", 15)
F_MONO_SM = _font("Courier New.ttf", 13)
F_OPTION = _font("Arial Bold.ttf", 14)
F_QNUM = _font("Arial.ttf", 15)
F_LEGEND = _font("Arial.ttf", 14)


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: float) -> list[str]:
    """Word-wraps `text` to `max_width`, measured with `font.getlength` — no
    ImageDraw/Image needed, so geometry can compute this without rendering anything."""
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if font.getlength(candidate) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def instructions_text(num_questions: int) -> str:
    return (
        f"Answer all {num_questions} questions. For each question, fully darken the "
        "bubble for the one correct option using a soft (HB/2B) pencil or black pen. Do "
        "not fold this sheet."
    )


@dataclass(frozen=True)
class Box:
    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.bottom - self.top


@dataclass(frozen=True)
class BubblePosition:
    question: int
    option: OptionLetter
    center: tuple[float, float]
    radius: float


class SheetGeometry:
    PAGE_W = 1240
    PAGE_H = 1754  # A4 @ 150dpi
    MARGIN = 70

    BAR_H = 120
    """Fixed barcode height — this is all header geometry needs; the barcode's exact
    *width* depends on the identity string's length, which the grader doesn't know in
    advance, so `barcode_region` below is deliberately generous rather than exact."""

    QR_SIZE = 100
    FOOTER_ZONE_H = 130
    INNER_PAD = 28

    GRID_R = 11
    GRID_NUM_COL_W = 40
    GRID_BUBBLE_GAP = 42
    GRID_ROW_PAD_RIGHT = 20
    GRID_COL_GAP = 40
    GRID_HEADER_H = 30
    GRID_ROW_H = 28
    """Fixed row height — a bubble can't shrink below a fillable/readable size just
    because a sheet has more questions; see `_compute_grid_layout`."""

    def __init__(self, spec: SheetSpec, mode: Mode) -> None:
        self.spec = spec
        self.mode = mode
        self._columns, self._rows_per_column = self._compute_grid_layout()

    # ---- top-level boxes, in draw order -----------------------------------------

    @property
    def header_box(self) -> Box:
        bottom = max(self.MARGIN + 44 + 32 + 30, self.MARGIN + self.BAR_H + 20)
        return Box(self.MARGIN, self.MARGIN, self.PAGE_W - self.MARGIN, bottom)

    @property
    def instructions_box(self) -> Box:
        top = self.header_box.bottom + 22
        pad = 14
        line_h = 24
        left, right = self.MARGIN, self.PAGE_W - self.MARGIN
        lines = wrap_text(
            instructions_text(self.spec.num_questions), F_BODY, right - left - 2 * pad
        )
        height = pad * 2 + line_h * len(lines)
        return Box(left, top, right, top + height)

    @property
    def identity_box(self) -> Box | None:
        if self.mode is not Mode.ROSTER:
            return None
        top = self.instructions_box.bottom + 22
        return Box(self.MARGIN, top, self.PAGE_W - self.MARGIN, top + 64)

    @property
    def legend_top(self) -> float:
        identity = self.identity_box
        return (identity.bottom if identity else self.instructions_box.bottom) + 22

    @property
    def legend_bottom(self) -> float:
        r = 9
        return self.legend_top + 2 * r + 20

    @property
    def grid_box(self) -> Box:
        top = self.legend_bottom + 10
        bottom = self.PAGE_H - self.MARGIN - self.FOOTER_ZONE_H
        return Box(self.MARGIN, top, self.PAGE_W - self.MARGIN, bottom)

    @classmethod
    def qr_box(cls) -> Box:
        """Exact — the QR is always resized to QR_SIZE regardless of content. A
        classmethod (not an instance property) because it depends only on page-level
        constants, not on a specific SheetSpec/Mode — the grader needs to find and
        decode this *before* it knows the spec, to learn the spec from it."""
        left = cls.PAGE_W - cls.MARGIN - cls.QR_SIZE
        top = cls.PAGE_H - cls.MARGIN - cls.QR_SIZE
        return Box(left, top, left + cls.QR_SIZE, top + cls.QR_SIZE)

    @classmethod
    def barcode_region(cls) -> Box:
        """Generous, not exact — see BAR_H docstring. Covers the whole top-right
        quadrant of the header at the fixed barcode height, wide enough for any
        reasonable identity string. Also a classmethod: the identity barcode is found
        independently of which sheet spec it turns out to belong to."""
        top = cls.MARGIN
        return Box(cls.PAGE_W / 2, top, cls.PAGE_W - cls.MARGIN, top + cls.BAR_H)

    # ---- grid geometry ------------------------------------------------------------

    @property
    def columns(self) -> int:
        return self._columns

    @property
    def rows_per_column(self) -> int:
        return self._rows_per_column

    def block_width(self) -> int:
        return (
            self.GRID_NUM_COL_W
            + self.spec.num_options * self.GRID_BUBBLE_GAP
            + self.GRID_ROW_PAD_RIGHT
        )

    def _compute_grid_layout(self) -> tuple[int, int]:
        """Rows and columns both *accrue to* the question/option counts — never a
        hand-picked column count. A fixed physical row height; a column count derived
        from how many rows of that fixed height fit the available height, capped by
        how many columns physically fit the page width for this option count. If even
        the max column count can't fit every question, raises rather than shrinking
        bubbles below a usable size."""
        box = self.grid_box
        available_w = box.width - 2 * self.INNER_PAD
        available_h = box.height - 2 * self.INNER_PAD

        max_columns = max(
            1,
            int(
                (available_w + self.GRID_COL_GAP)
                // (self.block_width() + self.GRID_COL_GAP)
            ),
        )
        max_rows_per_column = max(
            1, int((available_h - self.GRID_HEADER_H) // self.GRID_ROW_H)
        )

        columns = math.ceil(self.spec.num_questions / max_rows_per_column)
        if columns > max_columns:
            raise SheetTooDenseError(
                f"{self.spec.num_questions} questions at {self.spec.num_options} "
                f"options don't fit this sheet format: max is "
                f"{max_columns * max_rows_per_column} questions "
                f"({max_columns} columns x {max_rows_per_column} rows)."
            )

        return columns, math.ceil(self.spec.num_questions / columns)

    def bubble_positions(self) -> list[BubblePosition]:
        """Every bubble's center + radius, in the exact draw order — the grader reads
        these positions directly instead of re-detecting them from pixels."""
        box = self.grid_box
        content_left = box.left + self.INNER_PAD
        content_top = box.top + self.INNER_PAD

        option_letters = OptionLetter.sequence(self.spec.num_options)
        block_w = self.block_width()
        positions: list[BubblePosition] = []

        q = 1
        for c in range(self._columns):
            col_x = content_left + c * (block_w + self.GRID_COL_GAP)
            row_y = content_top + self.GRID_HEADER_H
            for _ in range(self._rows_per_column):
                if q > self.spec.num_questions:
                    break
                for i, letter in enumerate(option_letters):
                    cx = col_x + self.GRID_NUM_COL_W + i * self.GRID_BUBBLE_GAP + self.GRID_R
                    cy = row_y + self.GRID_ROW_H / 2
                    positions.append(BubblePosition(q, letter, (cx, cy), self.GRID_R))
                row_y += self.GRID_ROW_H
                q += 1

        return positions
