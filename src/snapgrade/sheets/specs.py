from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import openpyxl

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


class CorrectionMatrixFileError(ValueError):
    """Raised when a correction matrix Excel file itself is malformed — missing
    headers, a non-numeric question — distinct from `InvalidCorrectionMatrixError`,
    which is about well-formed content not matching a `SheetSpec`."""


def _header_index(headers: list, name: str) -> int:
    normalized = [str(h).strip().lower() if h is not None else "" for h in headers]
    try:
        return normalized.index(name.lower())
    except ValueError:
        raise CorrectionMatrixFileError(
            f"correction matrix is missing a {name!r} column header."
        ) from None


@dataclass(frozen=True)
class SheetSpec:
    sheet_type: SheetType
    num_questions: int
    num_options: int


@dataclass(frozen=True)
class ExamDetails:
    """The header/instructions text a sheet is rendered with — separate from
    `SheetSpec` (which is only the layout-driving question/option counts) so the two
    can vary independently. An empty `instructions` auto-generates from the spec's
    question count via `instructions_text()`."""

    school_name: str = "Northfield Community College"
    exam_name: str = "Mathematics — End of Term Assessment"
    instructions: str = ""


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
    """Question number -> correct answer letter. Buildable from a plain dict
    (`from_dict`) or a `Question`/`Answer` Excel file (`from_excel`) — either way the
    shape and the `validate`/`answer_for` contract are the same."""

    answers: dict[int, OptionLetter]

    @classmethod
    def from_dict(cls, raw: dict[int, str]) -> "CorrectionMatrix":
        return cls({question: OptionLetter(letter.upper()) for question, letter in raw.items()})

    @classmethod
    def from_excel(cls, path: Path | str) -> "CorrectionMatrix":
        """Reads a `Question` / `Answer` correction matrix from the first worksheet —
        one row per question, one letter per answer. Multi-select answers (e.g. "AB")
        are documented future work, not handled here."""
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        sheet = workbook.active
        rows = sheet.iter_rows(values_only=True)
        try:
            headers = list(next(rows))
        except StopIteration:
            raise CorrectionMatrixFileError(f"{path}: correction matrix is empty.") from None

        question_col = _header_index(headers, "Question")
        answer_col = _header_index(headers, "Answer")

        raw: dict[int, str] = {}
        for row in rows:
            question, answer = row[question_col], row[answer_col]
            if question is None:
                continue
            try:
                raw[int(question)] = str(answer).strip()
            except (TypeError, ValueError):
                raise CorrectionMatrixFileError(
                    f"correction matrix row has a non-numeric question: {question!r}."
                ) from None

        return cls.from_dict(raw)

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
