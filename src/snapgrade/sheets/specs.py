from __future__ import annotations

from dataclasses import dataclass

from .enums import Mode, MarkKind, OptionLetter, SheetType


class SheetTooDenseError(ValueError):
    """Raised when a question/option count can't fit a sheet format at all, even at
    the maximum column count — a hard validation instead of silently cramming
    illegible rows onto the page."""


class InvalidMarkError(ValueError):
    """Raised when a debug BubbleMark references a question/option outside the sheet's
    actual range — almost always a typo in the test setup, not a real scenario."""


class InvalidCorrectionMatrixError(ValueError):
    """Raised when a correction matrix doesn't match a sheet's question/option counts —
    caught at load time rather than producing wrong grades silently."""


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


@dataclass(frozen=True)
class BubbleMark:
    """One shaded bubble to draw for debug/testing — e.g. simulating a filled,
    partially-filled, or crossed-out mark at a specific question/option, including
    deliberately ambiguous cases like two filled options on the same question. Also
    the basis for a later "generate a pre-filled test sheet" feature."""

    question: int
    option: OptionLetter
    kind: MarkKind = MarkKind.FILLED


@dataclass(frozen=True)
class CorrectionMatrix:
    """Question number -> correct answer letter. Built from a plain dict for now — the
    Excel-loading path (a later project phase) adds a `from_excel(...)` constructor
    without changing this class's shape or its `validate`/`answer_for` contract."""

    answers: dict[int, OptionLetter]

    @classmethod
    def from_dict(cls, raw: dict[int, str]) -> "CorrectionMatrix":
        return cls({question: OptionLetter(letter.upper()) for question, letter in raw.items()})

    def validate(self, spec: SheetSpec) -> None:
        expected = set(range(1, spec.num_questions + 1))
        actual = set(self.answers)
        if actual != expected:
            problems = []
            if missing := sorted(expected - actual):
                problems.append(f"missing questions {missing}")
            if extra := sorted(actual - expected):
                problems.append(f"unexpected questions {extra}")
            raise InvalidCorrectionMatrixError(
                f"correction matrix doesn't match a {spec.num_questions}-question "
                f"sheet: {'; '.join(problems)}."
            )

        valid_options = set(OptionLetter.sequence(spec.num_options))
        for question, letter in self.answers.items():
            if letter not in valid_options:
                raise InvalidCorrectionMatrixError(
                    f"question {question}: answer {letter} is out of range for a "
                    f"{spec.num_options}-option sheet."
                )

    def answer_for(self, question: int) -> OptionLetter:
        return self.answers[question]
