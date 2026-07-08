from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ..widgets import Card, Divider, EmptyState, FileDropZone, PrimaryButton, Section


class GradeScreen(QWidget):
    """Static layout for the grading flow: correction-matrix upload, scanned-sheet
    upload, an optional roster import (used only to match detected student IDs at
    export time — independent of Generate's roster import), and a results area. Not
    wired to real OMR/export logic yet — UI shape only."""

    def __init__(self, *, parent=None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 28)
        outer.setSpacing(20)

        outer.addWidget(
            Section(
                "Grade scanned sheets",
                "Upload the correction matrix and scans for this session.",
            )
        )

        uploads_row = QHBoxLayout()
        uploads_row.setSpacing(16)

        matrix_card = Card()
        matrix_card.add(
            FileDropZone(
                "Correction matrix",
                "Excel file: question number → correct answer letter.",
                extensions=(".xlsx", ".xls"),
                browse_label="Browse Excel file",
            )
        )
        uploads_row.addWidget(matrix_card)

        scans_card = Card()
        scans_card.add(
            FileDropZone(
                "Scanned sheets",
                "Drop scanned images or a PDF of the filled answer sheets.",
                extensions=(".pdf", ".png", ".jpg", ".jpeg"),
                browse_label="Browse scans",
            )
        )
        uploads_row.addWidget(scans_card)

        outer.addLayout(uploads_row)

        roster_card = Card()
        roster_card.add(
            FileDropZone(
                "Student roster (optional)",
                "Match detected student IDs to a name/class in the final export.",
                extensions=(".xlsx", ".xls"),
                browse_label="Browse Excel file",
            )
        )
        outer.addWidget(roster_card)

        actions_row = QHBoxLayout()
        actions_row.addStretch(1)
        actions_row.addWidget(PrimaryButton("Grade && export", "fa5s.file-export"))
        outer.addLayout(actions_row)

        outer.addWidget(Divider())

        results_card = Card(elevation="")
        results_card.add(
            EmptyState(
                "No results yet",
                "Upload a correction matrix and scanned sheets, then grade to see "
                "results here.",
                icon_name="fa5s.check-double",
            )
        )
        outer.addWidget(results_card, 1)
