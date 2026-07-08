from __future__ import annotations

from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..widgets import (
    Card,
    Divider,
    EmptyState,
    FieldRow,
    FilePathField,
    PrimaryButton,
    SegmentedControl,
    Section,
    Select,
    Text,
)


class GenerateScreen(QWidget):
    """Static layout for the sheet-generation flow: mode toggle, generation form, an
    optional roster import (Roster mode only), a sheet-type selector, and a preview
    panel. Not wired to real generation logic yet — UI shape only."""

    def __init__(self, *, parent=None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 28)
        outer.setSpacing(20)

        mode_control = SegmentedControl(
            [("anonymous", "Anonymous"), ("roster", "Roster")]
        )
        mode_control.changed.connect(self._on_mode_changed)
        outer.addWidget(
            Section(
                "Generate answer sheets",
                "Create print-ready sheets for a new exam session.",
                action=mode_control,
            )
        )

        form_card = Card()
        form_grid = QGridLayout()
        form_grid.setHorizontalSpacing(16)
        form_grid.setVerticalSpacing(14)

        form_grid.addWidget(FieldRow("School name", QLineEdit()), 0, 0)
        form_grid.addWidget(FieldRow("Exam name", QLineEdit()), 0, 1)

        instructions = QTextEdit()
        instructions.setPlaceholderText("Instructions shown at the top of each sheet…")
        instructions.setFixedHeight(72)
        form_grid.addWidget(FieldRow("Exam instructions", instructions), 1, 0, 1, 2)

        question_count = QSpinBox()
        question_count.setRange(1, 200)
        question_count.setValue(40)
        form_grid.addWidget(FieldRow("Number of questions", question_count), 2, 0)

        option_count = QSpinBox()
        option_count.setRange(2, 6)
        option_count.setValue(4)
        form_grid.addWidget(FieldRow("Options per question", option_count), 2, 1)

        # Placeholder single option — sheet types aren't decided yet (phase 2).
        sheet_type = Select([("standard", "Standard bubble sheet")])
        form_grid.addWidget(FieldRow("Sheet type", sheet_type), 3, 0)

        form_card.addLayout(form_grid)
        outer.addWidget(form_card)

        self._roster_card = Card()
        roster_field = FilePathField(
            dialog_title="Select student roster",
            name_filter="Excel files (*.xlsx *.xls)",
            browse_label="Browse…",
        )
        self._roster_card.add(FieldRow("Import student roster (Excel)", roster_field))
        self._roster_card.add(
            Text(
                "One sheet per row will be prefilled with that student's name and ID.",
                tone="muted",
            )
        )
        self._roster_card.setVisible(False)
        outer.addWidget(self._roster_card)

        actions_row = QHBoxLayout()
        actions_row.addStretch(1)
        actions_row.addWidget(PrimaryButton("Generate sheets", "fa5s.magic"))
        outer.addLayout(actions_row)

        outer.addWidget(Divider())

        preview_card = Card(elevation="")
        preview_card.add(
            EmptyState(
                "No sheets generated yet",
                "Fill in the form above and generate to see a preview here.",
                icon_name="fa5s.file-alt",
            )
        )
        outer.addWidget(preview_card, 1)

    def _on_mode_changed(self, key: str) -> None:
        self._roster_card.setVisible(key == "roster")
