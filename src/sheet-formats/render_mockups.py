"""Design-review mockups for candidate answer-sheet formats — a thin driver over
snapgrade.sheets (SheetGeometry + SheetMockupRenderer). Not the real generator (that
will be ReportLab-based) — this renders quick PNGs so we can eyeball layout, and
produces the fixtures the grader is tested against.

Run: uv run python src/sheet-formats/render_mockups.py
"""

from __future__ import annotations

from pathlib import Path

from snapgrade.sheets import (
    BubbleMark,
    IdentitySpec,
    MarkKind,
    Mode,
    OptionLetter,
    SheetMockupRenderer,
    SheetSpec,
    SheetTooDenseError,
    SheetType,
)

OUT_DIR = Path(__file__).parent / "images"
OUT_DIR.mkdir(exist_ok=True)

SPECS = [
    SheetSpec(SheetType.STANDARD, num_questions=105, num_options=5),
    SheetSpec(SheetType.COMPACT, num_questions=140, num_options=4),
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

# Debug fixture for the grader: Q17-A filled + Q17-D crossed should resolve to a clean
# single answer "A" (crossed = retracted, not a second vote) — not ambiguous. Q3-B is
# a partial fill and Q9-C is crossed with nothing else marked on that question, both
# exercised to see their measured ink ratios. Q25-A + Q25-B both filled is the genuine
# ambiguous case (two real fills on one question) — never guessed, always flagged.
# Everything else is blank.
DEBUG_MARKS = [
    BubbleMark(17, OptionLetter.A, MarkKind.FILLED),
    BubbleMark(17, OptionLetter.D, MarkKind.CROSSED),
    BubbleMark(3, OptionLetter.B, MarkKind.PARTIAL),
    BubbleMark(9, OptionLetter.C, MarkKind.CROSSED),
    BubbleMark(25, OptionLetter.A, MarkKind.FILLED),
    BubbleMark(25, OptionLetter.B, MarkKind.FILLED),
]


def main() -> None:
    for spec in SPECS:
        for mode, identity in IDENTITIES.items():
            try:
                img = SheetMockupRenderer(spec, identity).render()
            except SheetTooDenseError as error:
                print(f"skipped {spec.sheet_type}-{mode}: {error}")
                continue
            out_path = OUT_DIR / f"{spec.sheet_type}-{mode}.png"
            img.save(out_path)
            print(f"wrote {out_path}")

    debug_img = SheetMockupRenderer(
        SPECS[0], IDENTITIES[Mode.ANONYMOUS], DEBUG_MARKS
    ).render()
    debug_path = OUT_DIR / "debug-marks.png"
    debug_img.save(debug_path)
    print(f"wrote {debug_path}")


if __name__ == "__main__":
    main()
