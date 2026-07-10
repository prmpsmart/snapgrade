from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ..settings import GradeFormState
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
    wired to real OMR/export logic yet — UI shape only. Form values are restored from —
    and saved back to — `GradeFormState` so the form doesn't reset on every launch."""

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

        self._matrix_field = FilePathField(
            dialog_title="Select correction matrix",
            name_filter="Excel files (*.xlsx *.xls)",
        )
        inputs_card.add(FieldRow("Correction matrix (Excel)", self._matrix_field))
        inputs_card.add(Text("Question number → correct answer letter.", tone="muted"))

        self._scan_source_field = ScanSourceField()
        inputs_card.add(FieldRow("Scanned sheets", self._scan_source_field))
        inputs_card.add(
            Text("A folder of scanned images, or a single PDF.", tone="muted")
        )

        self._roster_field = FilePathField(
            dialog_title="Select student roster",
            name_filter="Excel files (*.xlsx *.xls)",
        )
        inputs_card.add(FieldRow("Student roster — optional (Excel)", self._roster_field))
        inputs_card.add(
            Text(
                "Matches detected student IDs to a name/class in the final export.",
                tone="muted",
            )
        )

        outer.addWidget(inputs_card)

        actions_row = QHBoxLayout()
        actions_row.addStretch(1)
        self._grade_button = PrimaryButton("Grade && export", "fa5s.file-export")
        self._grade_button.clicked.connect(self._on_grade_clicked)
        actions_row.addWidget(self._grade_button)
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

        self._apply_settings(GradeFormState.load())

    # ---- Settings persistence ------------------------------------------------------

    def _apply_settings(self, settings: GradeFormState) -> None:
        """Populates every field from a loaded `GradeFormState` snapshot."""
        self._matrix_field.setPath(settings.correction_matrix_path)
        self._scan_source_field.setPath(settings.scan_source_path)
        self._roster_field.setPath(settings.roster_path)

    def _collect_settings(self) -> GradeFormState:
        """Reads every field into a fresh `GradeFormState` snapshot."""
        return GradeFormState(
            correction_matrix_path=self._matrix_field.path(),
            scan_source_path=self._scan_source_field.path(),
            roster_path=self._roster_field.path(),
        )

    def _on_grade_clicked(self) -> None:
        self._collect_settings().save()
        # Real grading/export logic is wired up separately — this screen only owns
        # form state persistence for now.
