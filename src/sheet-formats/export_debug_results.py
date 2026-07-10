"""Runs the full Excel round trip against debug-marks.png: loads
excel/correction_matrix.xlsx and excel/roster.xlsx (built by build_excel_fixtures.py),
grades the fixture, and writes excel/results.xlsx via export_results — then prints the
Summary row's computed numbers for manual cross-check against grade_debug_marks.py's
EXPECTED_NOTES.

Run: uv run python src/sheet-formats/build_excel_fixtures.py
     uv run python src/sheet-formats/export_debug_results.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from snapgrade.grading import SheetGrader, export_results
from snapgrade.sheets import CorrectionMatrix, load_roster

ROOT = Path(__file__).parent
IMAGE_PATH = ROOT / "images" / "debug-marks.png"
EXCEL_DIR = ROOT / "excel"


def main() -> None:
    correction_matrix = CorrectionMatrix.from_excel(EXCEL_DIR / "correction_matrix.xlsx")
    roster = load_roster(EXCEL_DIR / "roster.xlsx")

    image = np.array(Image.open(IMAGE_PATH).convert("RGB"))
    result = SheetGrader().grade(image, correction_matrix)

    results_path = EXCEL_DIR / "results.xlsx"
    export_results([result], results_path, roster)
    print(f"wrote {results_path}")

    total_filled = sum(1 for q in result.questions if q.status.value == "answered")
    total_blank = sum(1 for q in result.questions if q.status.value == "blank")
    flagged = len(result.flagged_questions)
    print(f"identity: {result.identity_code}")
    print(f"total filled: {total_filled}, blank: {total_blank}, flagged: {flagged}")
    print(f"total correct: {result.total_correct} / {len(result.questions)}")


if __name__ == "__main__":
    main()
