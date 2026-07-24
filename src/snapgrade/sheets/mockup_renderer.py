"""Renders a sheet from `SheetGeometry` — as a PNG for design review and as the
grader's test fixtures, and as a print-ready PDF (`render_pdf`) via `pdf_export`,
which just drops the rendered image onto a full A4 page. No separate vector
redrawing: the image *is* the page."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

from .codecs import make_barcode, make_qr
from .enums import MarkKind, OptionLetter
from .geometry import (
    F_BODY,
    F_EXAM,
    F_LABEL,
    F_LEGEND,
    F_MONO_SM,
    F_OPTION,
    F_QNUM,
    F_SCHOOL,
    SheetGeometry,
    instructions_text,
    wrap_text,
)
from .pdf_export import save_as_pdf
from .specs import BubbleMark, ExamDetails, IdentitySpec, InvalidMarkError, SheetSpec


class SheetMockupRenderer:
    """Renders one sheet from a `SheetSpec` + `IdentitySpec` (+ optional `ExamDetails`
    and/or debug marks) as a PNG (`render`) or a print-ready PDF (`render_pdf`). Draws
    exactly where `SheetGeometry` says — never recomputes a position itself, so the
    drawn output and the grader's expectations can't drift apart."""

    INK = (26, 26, 26)
    MUTED = (110, 110, 110)
    LINE = (60, 60, 60)
    BOX_BORDER = (180, 180, 180)
    BOX_FILL = (247, 247, 245)
    STRIPE_FILL = (249, 249, 247)
    MARK_FILL = (20, 20, 20)

    def __init__(
        self,
        spec: SheetSpec,
        identity: IdentitySpec,
        marks: list[BubbleMark] | None = None,
        details: ExamDetails | None = None,
    ) -> None:
        self.spec = spec
        self.identity = identity
        self.details = details or ExamDetails()
        self.geometry = SheetGeometry(spec, identity.mode)
        self.marks_by_position = self._validate_marks(marks or [])

    def _validate_marks(
        self, marks: list[BubbleMark]
    ) -> dict[tuple[int, OptionLetter], MarkKind]:
        valid_options = set(OptionLetter.sequence(self.spec.num_options))
        by_position: dict[tuple[int, OptionLetter], MarkKind] = {}
        for mark in marks:
            if not (1 <= mark.question <= self.spec.num_questions):
                raise InvalidMarkError(
                    f"question {mark.question} is out of range — this sheet only has "
                    f"{self.spec.num_questions} questions."
                )
            if mark.option not in valid_options:
                raise InvalidMarkError(
                    f"option {mark.option} is out of range — this sheet only has "
                    f"{self.spec.num_options} options (A-{sorted(valid_options)[-1]})."
                )
            by_position[(mark.question, mark.option)] = mark.kind
        return by_position

    def render(self) -> Image.Image:
        img = Image.new("RGB", (SheetGeometry.PAGE_W, SheetGeometry.PAGE_H), "white")
        draw = ImageDraw.Draw(img)

        self._draw_header(draw, img)
        self._draw_instructions(draw)
        self._draw_identity_block(draw)
        self._draw_legend(draw)
        self._draw_bubble_grid(draw)
        self._draw_footer_zone(draw, img)

        return img

    def render_pdf(self, path: Path | str) -> None:
        """Renders this sheet and writes it straight to a print-ready PDF."""
        save_as_pdf(self.render(), path)

    # ---- sections, in draw order --------------------------------------------------

    def _draw_header(self, draw: ImageDraw.ImageDraw, img: Image.Image) -> None:
        g = self.geometry
        draw.text(
            (g.MARGIN, g.MARGIN), self.details.school_name, font=F_SCHOOL, fill=self.INK
        )
        draw.text(
            (g.MARGIN, g.MARGIN + 44),
            self.details.exam_name,
            font=F_EXAM,
            fill=self.MUTED,
        )

        # Barcode — identity only (sequential Anonymous count or Roster student ID).
        # The QR (sheet metadata) lives separately, bottom-right of the page.
        bar_img = make_barcode(self.identity.code)
        bar_w = int(bar_img.width * (g.BAR_H / bar_img.height) * 2.4)
        bar_img = bar_img.resize((bar_w, g.BAR_H))
        bar_x = g.PAGE_W - g.MARGIN - bar_w
        img.paste(bar_img, (bar_x, g.MARGIN))

        header = g.header_box
        draw.line(
            [(header.left, header.bottom), (header.right, header.bottom)],
            fill=self.LINE,
            width=2,
        )

    def _draw_instructions(self, draw: ImageDraw.ImageDraw) -> None:
        box = self.geometry.instructions_box
        pad = 14
        line_h = 24
        lines = wrap_text(
            self.details.instructions or instructions_text(self.spec.num_questions),
            F_BODY,
            box.width - 2 * pad,
        )

        draw.rounded_rectangle(
            [box.left, box.top, box.right, box.bottom],
            radius=8,
            outline=self.BOX_BORDER,
            fill=self.BOX_FILL,
        )
        for i, line in enumerate(lines):
            draw.text(
                (box.left + pad, box.top + pad + i * line_h),
                line,
                font=F_BODY,
                fill=self.INK,
            )

    def _draw_identity_block(self, draw: ImageDraw.ImageDraw) -> None:
        box = self.geometry.identity_box
        if box is None:
            return

        draw.rounded_rectangle(
            [box.left, box.top, box.right, box.bottom],
            radius=8,
            outline=self.BOX_BORDER,
            fill=(255, 255, 255),
        )

        fields = [
            ("NAME", self.identity.name),
            ("STUDENT ID", self.identity.student_id),
            ("CLASS", self.identity.student_class),
        ]
        col_w = box.width / len(fields)
        for i, (label, value) in enumerate(fields):
            fx = box.left + i * col_w + 20
            draw.text((fx, box.top + 12), label, font=F_LABEL, fill=self.MUTED)
            draw.text((fx, box.top + 32), value, font=F_EXAM, fill=self.INK)
            if i > 0:
                draw.line(
                    [(box.left + i * col_w, box.top + 10), (box.left + i * col_w, box.bottom - 10)],
                    fill=self.BOX_BORDER,
                    width=1,
                )

    @staticmethod
    def draw_bubble_mark(
        draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, kind: MarkKind | None
    ) -> None:
        """Draws one bubble at (cx, cy). `kind=None` is the normal unmarked state
        (empty outline); otherwise draws the shaded mark. Shared by the legend
        illustration and the actual grid so both always agree on what each mark state
        looks like."""
        ink, fill = SheetMockupRenderer.INK, SheetMockupRenderer.MARK_FILL
        bbox = [cx - r, cy - r, cx + r, cy + r]
        if kind is None:
            draw.ellipse(bbox, outline=ink, width=2)
        elif kind is MarkKind.FILLED:
            draw.ellipse(bbox, outline=ink, width=2, fill=fill)
        elif kind is MarkKind.PARTIAL:
            draw.ellipse(bbox, outline=ink, width=2)
            draw.pieslice(bbox, start=200, end=340, fill=fill)
        else:
            draw.ellipse(bbox, outline=ink, width=2)
            draw.line([(cx - r, cy - r), (cx + r, cy + r)], fill=fill, width=2)
            draw.line([(cx - r, cy + r), (cx + r, cy - r)], fill=fill, width=2)

    def _draw_legend(self, draw: ImageDraw.ImageDraw) -> None:
        items = [
            (MarkKind.FILLED, "Fill completely"),
            (MarkKind.PARTIAL, "Avoid: partial"),
            (MarkKind.CROSSED, "Avoid: crossed"),
        ]
        top = self.geometry.legend_top
        x = self.geometry.MARGIN
        r = 9
        cy = top + r + 2

        for kind, caption in items:
            self.draw_bubble_mark(draw, x + r, cy, r, kind)
            draw.text((x + 2 * r + 10, top - 3), caption, font=F_LEGEND, fill=self.MUTED)
            x += 2 * r + 10 + draw.textlength(caption, font=F_LEGEND) + 34

    def _draw_bubble_grid(self, draw: ImageDraw.ImageDraw) -> None:
        g = self.geometry
        box = g.grid_box
        draw.rounded_rectangle(
            [box.left, box.top, box.right, box.bottom],
            radius=10,
            outline=self.BOX_BORDER,
            width=2,
        )

        content_left = box.left + g.INNER_PAD
        content_top = box.top + g.INNER_PAD
        option_letters = OptionLetter.sequence(self.spec.num_options)
        block_w = g.block_width()

        # Decoration (letter headers, zebra striping, question numbers) is drawn with
        # the same loop shape SheetGeometry.bubble_positions() uses internally, so it
        # always lines up with the actual bubble positions below.
        q = 1
        for c in range(g.columns):
            col_x = content_left + c * (block_w + g.GRID_COL_GAP)
            for i, letter in enumerate(option_letters):
                lx = col_x + g.GRID_NUM_COL_W + i * g.GRID_BUBBLE_GAP
                draw.text((lx - 5, content_top), letter, font=F_OPTION, fill=self.MUTED)

            row_y = content_top + g.GRID_HEADER_H
            for row_index in range(g.rows_per_column):
                if q > self.spec.num_questions:
                    break
                if row_index % 2 == 1:
                    draw.rectangle(
                        [
                            col_x - 8,
                            row_y,
                            col_x + block_w - g.GRID_ROW_PAD_RIGHT + 8,
                            row_y + g.GRID_ROW_H,
                        ],
                        fill=self.STRIPE_FILL,
                    )
                draw.text(
                    (col_x, row_y + g.GRID_ROW_H / 2 - 9),
                    f"{q}.",
                    font=F_QNUM,
                    fill=self.INK,
                )
                row_y += g.GRID_ROW_H
                q += 1

        for bubble in g.bubble_positions():
            kind = self.marks_by_position.get((bubble.question, bubble.option))
            self.draw_bubble_mark(draw, *bubble.center, bubble.radius, kind)

    def _draw_footer_zone(self, draw: ImageDraw.ImageDraw, img: Image.Image) -> None:
        g = self.geometry
        # QR — sheet metadata (type/mode/question count/option count) so grading can
        # reconstruct the exact SheetGeometry used at generation time before it ever
        # looks at bubble pixels. `mode` matters because Roster's identity block
        # shifts the grid's vertical position relative to Anonymous.
        metadata = json.dumps(
            {
                "type": self.spec.sheet_type,
                "mode": self.identity.mode,
                "q": self.spec.num_questions,
                "opt": self.spec.num_options,
            }
        )
        qr_box = g.qr_box()
        qr_img = make_qr(metadata).resize((int(qr_box.width), int(qr_box.height)))
        img.paste(qr_img, (int(qr_box.left), int(qr_box.top)))

        text_lines = [
            f"Sheet ID: {self.identity.code}",
            f"Format: {self.spec.sheet_type.label}    ·    Page 1/1",
        ]
        text_y = qr_box.top + qr_box.height / 2 - (len(text_lines) * 18) / 2
        for line in text_lines:
            draw.text((g.MARGIN, text_y), line, font=F_MONO_SM, fill=self.MUTED)
            text_y += 18
