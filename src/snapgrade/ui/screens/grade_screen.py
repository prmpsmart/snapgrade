from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QScrollArea,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from snapgrade.grading import (
    CodeDecodeError,
    SheetGrader,
    export_results,
    load_scan_images,
    summarize,
)
from snapgrade.sheets import CorrectionMatrix, load_roster

from ..settings import GradeFormState
from ..widgets import (
    Banner,
    Card,
    DataTable,
    Divider,
    EmptyState,
    FieldRow,
    FilePathField,
    PrimaryButton,
    SaveFileField,
    ScanSourceField,
    Section,
    Text,
)

_SUMMARY_HEADERS = [
    "Student ID",
    "Name",
    "Total Filled",
    "Flagged (Ambiguous)",
    "Total Blank",
    "Total Questions",
]
_CM_HEADERS = ["Total Correct", "Score %"]


class GradeScreen(QWidget):
    """The grading flow: correction-matrix upload, scanned-sheet upload, an optional
    roster import (used only to match detected student IDs at export time —
    independent of Generate's roster import), and a results table. Form values are
    restored from — and saved back to — `GradeFormState` so the form doesn't reset on
    every launch."""

    def __init__(self, *, parent=None) -> None:
        super().__init__(parent)
        content = QWidget()
        content.setObjectName("screenViewport")
        outer = QVBoxLayout(content)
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

        self._results_output_field = SaveFileField(
            dialog_title="Save results",
            name_filter="Excel files (*.xlsx)",
            default_name="results.xlsx",
        )
        inputs_card.add(FieldRow("Export results to (Excel)", self._results_output_field))

        outer.addWidget(inputs_card)

        self._banner_slot = QVBoxLayout()
        self._banner_slot.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(self._banner_slot)
        self._banner: Banner | None = None

        actions_row = QHBoxLayout()
        actions_row.addStretch(1)
        self._grade_button = PrimaryButton("Grade && export", "fa5s.file-export")
        self._grade_button.clicked.connect(self._on_grade_clicked)
        actions_row.addWidget(self._grade_button)
        outer.addLayout(actions_row)

        outer.addWidget(Divider())

        self._results_card = Card(elevation="")
        self._results_empty = EmptyState(
            "No results yet",
            "Upload a correction matrix and scanned sheets, then grade to see "
            "results here.",
            icon_name="fa5s.check-double",
        )
        self._results_card.add(self._results_empty)
        self._results_table: DataTable | None = None
        outer.addWidget(self._results_card, 1)

        self._apply_settings(GradeFormState.load())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)

    # ---- Settings persistence ------------------------------------------------------

    def _apply_settings(self, settings: GradeFormState) -> None:
        """Populates every field from a loaded `GradeFormState` snapshot."""
        self._matrix_field.setPath(settings.correction_matrix_path)
        self._scan_source_field.setPath(settings.scan_source_path)
        self._roster_field.setPath(settings.roster_path)
        self._results_output_field.setPath(settings.results_output_path)

    def _collect_settings(self) -> GradeFormState:
        """Reads every field into a fresh `GradeFormState` snapshot."""
        return GradeFormState(
            correction_matrix_path=self._matrix_field.path(),
            scan_source_path=self._scan_source_field.path(),
            roster_path=self._roster_field.path(),
            results_output_path=self._results_output_field.path(),
        )

    # ---- Feedback --------------------------------------------------------------------

    def _show_banner(self, text: str, *, tone: str) -> None:
        if self._banner is not None:
            self._banner_slot.removeWidget(self._banner)
            self._banner.deleteLater()
        self._banner = Banner(text, tone=tone)
        self._banner_slot.addWidget(self._banner)

    def _show_results(self, results, roster_by_id, has_cm: bool) -> None:
        headers = list(_SUMMARY_HEADERS) + (_CM_HEADERS if has_cm else [])

        if self._results_table is not None:
            self._results_card.layout().removeWidget(self._results_table)
            self._results_table.deleteLater()

        table = DataTable(headers)
        table.setRowCount(len(results))
        for row, result in enumerate(results):
            summary = summarize(result, roster_by_id)
            values = [
                summary.student_id,
                summary.name,
                str(summary.total_filled),
                str(summary.flagged),
                str(summary.total_blank),
                str(summary.total_questions),
            ]
            if has_cm:
                values += [str(summary.total_correct), str(summary.score)]
            for col, value in enumerate(values):
                table.setItem(row, col, QTableWidgetItem(value))

        self._results_table = table
        self._results_card.add(table, 1)
        self._results_empty.setVisible(False)
        table.setVisible(True)

    # ---- Actions -----------------------------------------------------------------

    def _on_grade_clicked(self) -> None:
        settings = self._collect_settings()
        settings.save()

        try:
            if not settings.scan_source_path:
                raise ValueError("Choose a folder of scans or a scanned-sheets PDF.")
            if not settings.results_output_path:
                raise ValueError("Choose where to export the results.")

            correction_matrix = (
                CorrectionMatrix.from_excel(settings.correction_matrix_path)
                if settings.correction_matrix_path
                else None
            )
            images = load_scan_images(settings.scan_source_path)
            roster = load_roster(settings.roster_path) if settings.roster_path else None
            roster_by_id = {entry.student_id: entry for entry in roster} if roster else {}

            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self._grade_button.setEnabled(False)
            try:
                results = []
                unreadable = 0
                grader = SheetGrader()
                for image in images:
                    try:
                        results.append(grader.grade(image, correction_matrix))
                    except CodeDecodeError:
                        unreadable += 1

                if not results:
                    raise ValueError(
                        "None of the supplied sheets could be read — check the scan "
                        "quality and try again."
                    )

                export_results(results, settings.results_output_path, roster)
            finally:
                self._grade_button.setEnabled(True)
                QApplication.restoreOverrideCursor()
        except (ValueError, OSError) as error:
            self._show_banner(str(error), tone="danger")
            return

        has_cm = correction_matrix is not None
        self._show_results(results, roster_by_id, has_cm)

        message = f"Graded {len(results)} sheet(s)."
        if unreadable:
            message += f" {unreadable} sheet(s) were unreadable and skipped."
        message += f" Exported to {settings.results_output_path}."
        self._show_banner(message, tone="success" if not unreadable else "warning")
