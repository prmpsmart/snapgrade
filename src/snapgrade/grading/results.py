from __future__ import annotations

from dataclasses import dataclass

from snapgrade.sheets import AnswerStatus, OptionLetter, SheetType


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
