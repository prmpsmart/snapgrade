"""Runs SheetGrader against debug-marks.png to validate the grading pipeline against
known marks. Not a formal test suite yet — prints results for manual verification and
fill-threshold tuning.

Run: uv run python src/sheet-formats/grade_debug_marks.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from snapgrade.grading import SheetGrader
from snapgrade.sheets import AnswerStatus

IMAGE_PATH = Path(__file__).parent / "images" / "debug-marks.png"

# From render_mockups.py's DEBUG_MARKS — everything else on the sheet should be blank.
EXPECTED_NOTES = {
    17: "A filled + D crossed -> expect ANSWERED A (crossed = retracted, not a vote)",
    3: "B partial fill -> exploratory, check the measured ratio",
    9: "C crossed, nothing else marked -> expect BLANK",
    25: "A + B both filled -> expect AMBIGUOUS",
}


def main() -> None:
    image = np.array(Image.open(IMAGE_PATH).convert("RGB"))
    result = SheetGrader().grade(image)

    print(f"identity: {result.identity_code}")
    print(f"sheet type: {result.sheet_type}")
    print(f"flagged (ambiguous): {[q.question for q in result.flagged_questions]}")
    print()

    interesting = sorted(
        {q.question for q in result.questions if q.status is not AnswerStatus.BLANK}
        | set(EXPECTED_NOTES)
    )
    for question in result.questions:
        if question.question not in interesting:
            continue
        ratios = ", ".join(f"{o}={r:.2f}" for o, r in question.ink_ratios.items())
        print(
            f"Q{question.question:>3}  status={question.status.value:<9} "
            f"detected={question.detected}  [{ratios}]"
        )
        if note := EXPECTED_NOTES.get(question.question):
            print(f"       expected: {note}")

    others_blank = all(
        q.status is AnswerStatus.BLANK
        for q in result.questions
        if q.question not in EXPECTED_NOTES
    )
    print()
    print(f"all other {len(result.questions) - len(EXPECTED_NOTES)} questions blank: {others_blank}")


if __name__ == "__main__":
    main()
