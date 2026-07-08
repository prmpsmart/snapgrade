from __future__ import annotations

from enum import StrEnum


class SheetType(StrEnum):
    STANDARD = "standard"
    COMPACT = "compact"

    @property
    def label(self) -> str:
        # No fixed column count in the name — columns are always derived from the
        # question/option counts (see SheetGeometry), never a hand-picked value.
        return {
            SheetType.STANDARD: "Standard",
            SheetType.COMPACT: "Compact",
        }[self]


class Mode(StrEnum):
    ANONYMOUS = "anonymous"
    ROSTER = "roster"


class MarkKind(StrEnum):
    """A bubble's mark state — used both for the legend's illustration and for actually
    shading a specific question/option when debug-testing the grader."""

    FILLED = "filled"
    PARTIAL = "partial"
    CROSSED = "crossed"


class OptionLetter(StrEnum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"
    F = "F"

    @classmethod
    def sequence(cls, count: int) -> list["OptionLetter"]:
        """The first `count` option letters, in order — the standard way every option
        loop (rendering or grading) enumerates a sheet's options."""
        return [cls(chr(ord("A") + i)) for i in range(count)]


class AnswerStatus(StrEnum):
    """A question's resolved state after grading — never guessed when uncertain."""

    BLANK = "blank"
    ANSWERED = "answered"
    AMBIGUOUS = "ambiguous"
