"""Builds sample Excel fixtures for the roster and correction-matrix importers, and for
exercising `export_results` end to end: excel/roster.xlsx and excel/correction_matrix.xlsx.

The correction matrix matches SPECS[0] (STANDARD, 105 questions, 5 options) from
render_mockups.py, the spec used to render debug-marks.png. Q17 is set to its actual
correct answer (A) so it grades ANSWERED-correct; every other question gets an
arbitrary cycling letter, since debug-marks.png leaves them all blank or ambiguous
regardless of what the "correct" answer says.

One roster row deliberately reuses debug-marks.png's Anonymous identity ("1004") so
export_debug_results.py can demonstrate the roster-name merge against that fixture too,
even though mixing an Anonymous sheet with a Roster list isn't a real usage pattern.

Run: uv run python src/sheet-formats/build_excel_fixtures.py
"""

from __future__ import annotations

from pathlib import Path

import openpyxl

ROOT = Path(__file__).parent
EXCEL_DIR = ROOT / "excel"

NUM_QUESTIONS = 105
LETTERS = ["A", "B", "C", "D", "E"]


def build_correction_matrix() -> None:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Correction Matrix"
    sheet.append(["Question", "Answer"])

    for question in range(1, NUM_QUESTIONS + 1):
        answer = "A" if question == 17 else LETTERS[question % len(LETTERS)]
        sheet.append([question, answer])

    path = EXCEL_DIR / "correction_matrix.xlsx"
    workbook.save(path)
    print(f"wrote {path}")


def build_roster() -> None:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Roster"
    sheet.append(["Student ID", "Name", "Class"])

    sheet.append(["1004", "Debug Fixture Student", "N/A"])
    sheet.append(["20231041", "Amara N. Chukwu", "Grade 10 — A"])
    sheet.append(["20231042", "Femi O. Balogun", "Grade 10 — A"])

    path = EXCEL_DIR / "roster.xlsx"
    workbook.save(path)
    print(f"wrote {path}")


def main() -> None:
    EXCEL_DIR.mkdir(exist_ok=True)
    build_correction_matrix()
    build_roster()


if __name__ == "__main__":
    main()
