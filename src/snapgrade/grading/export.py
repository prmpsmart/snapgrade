"""Writes a batch of `GradingResult`s to Excel: a `Summary` sheet (one row per graded
sheet) and a `Detail` sheet (one row per graded sheet, one column per question) —
`Detail` cells are colored green/red per question when a correction matrix was used to
grade, and left uncolored for blank/ambiguous answers or when no matrix was supplied."""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from snapgrade.sheets import AnswerStatus, IdentitySpec

from .results import GradingResult

# Excel's standard "good"/"bad" conditional-formatting colors (full 8-digit ARGB —
# a 6-digit RGB string here serializes with a transparent 00 alpha byte instead of FF).
GREEN = PatternFill(start_color="FFC6EFCE", end_color="FFC6EFCE", fill_type="solid")
RED = PatternFill(start_color="FFFFC7CE", end_color="FFFFC7CE", fill_type="solid")


def export_results(
    results: list[GradingResult],
    path: Path | str,
    roster: list[IdentitySpec] | None = None,
) -> None:
    has_cm = any(
        question.correct_answer is not None
        for result in results
        for question in result.questions
    )
    roster_by_id = {entry.student_id: entry for entry in roster} if roster else {}

    workbook = openpyxl.Workbook()
    _write_summary(workbook.active, results, roster_by_id, has_cm)
    _write_detail(workbook.create_sheet("Detail"), results, has_cm)
    workbook.save(path)


def _write_summary(
    sheet: Worksheet,
    results: list[GradingResult],
    roster_by_id: dict[str, IdentitySpec],
    has_cm: bool,
) -> None:
    sheet.title = "Summary"
    headers = [
        "Student ID",
        "Name",
        "Total Filled",
        "Flagged (Ambiguous)",
        "Total Blank",
        "Total Questions",
    ]
    if has_cm:
        headers += ["Total Correct", "Score %"]
    sheet.append(headers)

    for result in results:
        entry = roster_by_id.get(result.identity_code)
        total_filled = sum(1 for q in result.questions if q.status is AnswerStatus.ANSWERED)
        flagged = sum(1 for q in result.questions if q.status is AnswerStatus.AMBIGUOUS)
        total_blank = sum(1 for q in result.questions if q.status is AnswerStatus.BLANK)
        total_questions = len(result.questions)

        row = [
            result.identity_code,
            entry.name if entry else "",
            total_filled,
            flagged,
            total_blank,
            total_questions,
        ]
        if has_cm:
            total_correct = result.total_correct
            score = round(100 * total_correct / total_questions, 1) if total_questions else 0.0
            row += [total_correct, score]
        sheet.append(row)


def _write_detail(sheet: Worksheet, results: list[GradingResult], has_cm: bool) -> None:
    num_questions = len(results[0].questions) if results else 0
    sheet.append(["Student ID"] + [f"Q{n}" for n in range(1, num_questions + 1)])

    for result in results:
        row_index = sheet.max_row + 1
        sheet.append(
            [result.identity_code]
            + ["".join(letter.value for letter in sorted(q.filled)) for q in result.questions]
        )

        if not has_cm:
            continue
        for col_index, question in enumerate(result.questions, start=2):
            if question.status is not AnswerStatus.ANSWERED or question.correct_answer is None:
                continue
            cell = sheet.cell(row=row_index, column=col_index)
            cell.fill = GREEN if question.is_correct else RED
