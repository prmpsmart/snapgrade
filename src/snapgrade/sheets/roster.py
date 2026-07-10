"""Loads a Roster-mode student list from Excel (`Student ID` / `Name` / `Class`
columns) into `IdentitySpec`s ready for `SheetMockupRenderer` — one sheet per student,
prefilled, barcode = student ID."""

from __future__ import annotations

from pathlib import Path

import openpyxl

from .enums import Mode
from .specs import IdentitySpec


class RosterImportError(ValueError):
    """Raised when a roster Excel file is missing required columns or a required cell
    in a row — caught at import time rather than generating a sheet with a blank ID."""


def _header_index(headers: list, name: str, *, required: bool) -> int | None:
    normalized = [str(h).strip().lower() if h is not None else "" for h in headers]
    try:
        return normalized.index(name.lower())
    except ValueError:
        if required:
            raise RosterImportError(f"roster is missing a {name!r} column header.") from None
        return None


def _cell_str(value: object) -> str:
    """Excel stores an ID typed as a number as a float (`20231041.0`) — normalize back
    to a plain digit string instead of carrying the `.0` into the barcode."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def load_roster(path: Path | str) -> list[IdentitySpec]:
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sheet = workbook.active
    rows = sheet.iter_rows(values_only=True)
    try:
        headers = list(next(rows))
    except StopIteration:
        raise RosterImportError(f"{path}: roster is empty.") from None

    id_col = _header_index(headers, "Student ID", required=True)
    name_col = _header_index(headers, "Name", required=True)
    class_col = _header_index(headers, "Class", required=False)

    roster: list[IdentitySpec] = []
    for row_number, row in enumerate(rows, start=2):
        if all(cell is None for cell in row):
            continue

        student_id = row[id_col]
        name = row[name_col]
        if student_id is None or str(student_id).strip() == "":
            raise RosterImportError(f"roster row {row_number}: missing Student ID.")
        if name is None or str(name).strip() == "":
            raise RosterImportError(f"roster row {row_number}: missing Name.")

        student_class = _cell_str(row[class_col]) if class_col is not None and row[class_col] is not None else ""
        code = _cell_str(student_id)
        roster.append(
            IdentitySpec(
                mode=Mode.ROSTER,
                code=code,
                name=_cell_str(name),
                student_id=code,
                student_class=student_class,
            )
        )

    return roster
