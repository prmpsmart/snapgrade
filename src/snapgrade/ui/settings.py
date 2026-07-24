"""Persisted form state for the Generate/Grade screens — every field a user would be
annoyed to re-type on every launch (school name, question count, last-used file paths,
...). Saved as JSON under `~/.snapgrade/`, loaded once when a screen is built and
written back whenever its primary action runs, so a save can never race a half-typed
field mid-session."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import ClassVar, TypeVar

logger = logging.getLogger(__name__)

SETTINGS_DIR: Path = Path.home() / ".snapgrade"

T = TypeVar("T", bound="FormState")


@dataclass
class FormState:
    """Base for a screen's persisted form fields — subclasses declare only the fields;
    loading and saving are generic and shared."""

    _FILENAME: ClassVar[str] = ""

    @classmethod
    def load(cls: type[T]) -> T:
        """Falls back to defaults if the file is missing, unreadable, or has an
        outdated shape (renamed/removed fields from an older version) — a settings
        file should never be able to crash the app on startup."""
        path = SETTINGS_DIR / cls._FILENAME
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()
        known_fields = cls.__dataclass_fields__.keys()
        return cls(**{key: value for key, value in raw.items() if key in known_fields})

    def save(self) -> None:
        path = SETTINGS_DIR / type(self)._FILENAME
        try:
            SETTINGS_DIR.mkdir(exist_ok=True)
            path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        except OSError as error:
            logger.warning("Could not save %s: %s", path, error)


@dataclass
class GenerateFormState(FormState):
    _FILENAME: ClassVar[str] = "generate_form.json"

    mode: str = "anonymous"
    school_name: str = ""
    exam_name: str = ""
    instructions: str = ""
    question_count: int = 40
    option_count: int = 4
    sheet_type: str = "standard"
    roster_path: str = ""
    sheet_count: int = 1
    start_id: str = "1001"
    output_folder: str = ""


@dataclass
class GradeFormState(FormState):
    _FILENAME: ClassVar[str] = "grade_form.json"

    correction_matrix_path: str = ""
    scan_source_path: str = ""
    roster_path: str = ""
    results_output_path: str = ""
