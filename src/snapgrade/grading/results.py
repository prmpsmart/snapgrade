from __future__ import annotations

from dataclasses import dataclass

from snapgrade.sheets import AnswerStatus, IdentitySpec, OptionLetter, SheetType


@dataclass(frozen=True)
class QuestionResult:
    question: int
    status: AnswerStatus
    detected: OptionLetter | None
    filled: list[OptionLetter]
    ink_ratios: dict[OptionLetter, float]
    correct_answer: OptionLetter | None = None

    @property
    def is_correct(self) -> bool | None:
        """None means "no correction matrix supplied" — unknown, not wrong. Blank and
        ambiguous questions always score as not-correct, distinct from an answered-
        but-wrong question, since `status` still tells them apart for review."""
        if self.correct_answer is None:
            return None
        return self.status is AnswerStatus.ANSWERED and self.detected == self.correct_answer


@dataclass(frozen=True)
class GradingResult:
    identity_code: str
    sheet_type: SheetType
    questions: list[QuestionResult]

    @property
    def total_correct(self) -> int:
        return sum(1 for q in self.questions if q.is_correct)

    @property
    def flagged_questions(self) -> list[QuestionResult]:
        """Questions that need a human look — never silently guessed."""
        return [q for q in self.questions if q.status is AnswerStatus.AMBIGUOUS]


@dataclass(frozen=True)
class SummaryRow:
    """One graded sheet's per-question tallies — the shape both the Excel `Summary`
    sheet and the Grade screen's results table are built from, so "what counts as
    filled/flagged/blank" is defined exactly once."""

    student_id: str
    name: str
    total_filled: int
    flagged: int
    total_blank: int
    total_questions: int
    total_correct: int | None
    score: float | None


def summarize(
    result: GradingResult, roster_by_id: dict[str, IdentitySpec] | None = None
) -> SummaryRow:
    entry = (roster_by_id or {}).get(result.identity_code)
    total_questions = len(result.questions)
    has_cm = any(q.correct_answer is not None for q in result.questions)
    total_correct = result.total_correct if has_cm else None
    score = (
        round(100 * total_correct / total_questions, 1)
        if has_cm and total_questions
        else None
    )
    return SummaryRow(
        student_id=result.identity_code,
        name=entry.name if entry else "",
        total_filled=sum(1 for q in result.questions if q.status is AnswerStatus.ANSWERED),
        flagged=sum(1 for q in result.questions if q.status is AnswerStatus.AMBIGUOUS),
        total_blank=sum(1 for q in result.questions if q.status is AnswerStatus.BLANK),
        total_questions=total_questions,
        total_correct=total_correct,
        score=score,
    )
