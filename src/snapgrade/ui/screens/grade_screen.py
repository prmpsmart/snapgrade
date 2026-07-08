from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ..widgets import (
    Card,
    Divider,
    EmptyState,
    FieldRow,
    FilePathField,
    PrimaryButton,
    ScanSourceField,
    Section,
    Text,
)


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

        inputs_card = Card()

        matrix_field = FilePathField(
            dialog_title="Select correction matrix",
            name_filter="Excel files (*.xlsx *.xls)",
        )
        inputs_card.add(FieldRow("Correction matrix (Excel)", matrix_field))
        inputs_card.add(
            Text("Question number → correct answer letter.", tone="muted")
        )

        inputs_card.add(FieldRow("Scanned sheets", ScanSourceField()))
        inputs_card.add(
            Text("A folder of scanned images, or a single PDF.", tone="muted")
        )

        roster_field = FilePathField(
            dialog_title="Select student roster",
            name_filter="Excel files (*.xlsx *.xls)",
        )
        inputs_card.add(FieldRow("Student roster — optional (Excel)", roster_field))
        inputs_card.add(
            Text(
                "Matches detected student IDs to a name/class in the final export.",
                tone="muted",
            )
        )

        outer.addWidget(inputs_card)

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
