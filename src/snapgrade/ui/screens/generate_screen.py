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

from ..settings import GenerateFormState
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
    panel. Not wired to real generation logic yet — UI shape only. Form values are
    restored from — and saved back to — `GenerateFormState` so the form doesn't reset
    on every launch."""

    def __init__(self, *, parent=None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 28)
        outer.setSpacing(20)

        self._mode_control = SegmentedControl(
            [("anonymous", "Anonymous"), ("roster", "Roster")]
        )
        self._mode_control.changed.connect(self._on_mode_changed)
        outer.addWidget(
            Section(
                "Generate answer sheets",
                "Create print-ready sheets for a new exam session.",
                action=self._mode_control,
            )
        )

        form_card = Card()
        form_grid = QGridLayout()
        form_grid.setHorizontalSpacing(16)
        form_grid.setVerticalSpacing(14)

        self._school_name_field = QLineEdit()
        form_grid.addWidget(FieldRow("School name", self._school_name_field), 0, 0)
        self._exam_name_field = QLineEdit()
        form_grid.addWidget(FieldRow("Exam name", self._exam_name_field), 0, 1)

        self._instructions_field = QTextEdit()
        self._instructions_field.setPlaceholderText(
            "Instructions shown at the top of each sheet…"
        )
        self._instructions_field.setFixedHeight(72)
        form_grid.addWidget(
            FieldRow("Exam instructions", self._instructions_field), 1, 0, 1, 2
        )

        self._question_count_field = QSpinBox()
        self._question_count_field.setRange(1, 200)
        self._question_count_field.setValue(40)
        form_grid.addWidget(
            FieldRow("Number of questions", self._question_count_field), 2, 0
        )

        self._option_count_field = QSpinBox()
        self._option_count_field.setRange(2, 6)
        self._option_count_field.setValue(4)
        form_grid.addWidget(
            FieldRow("Options per question", self._option_count_field), 2, 1
        )

        # Placeholder single option — sheet types aren't decided yet (phase 2).
        self._sheet_type_field = Select([("standard", "Standard bubble sheet")])
        form_grid.addWidget(FieldRow("Sheet type", self._sheet_type_field), 3, 0)

        form_card.addLayout(form_grid)
        outer.addWidget(form_card)

        self._roster_card = Card()
        self._roster_field = FilePathField(
            dialog_title="Select student roster",
            name_filter="Excel files (*.xlsx *.xls)",
            browse_label="Browse…",
        )
        self._roster_card.add(FieldRow("Import student roster (Excel)", self._roster_field))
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
        self._generate_button = PrimaryButton("Generate sheets", "fa5s.magic")
        self._generate_button.clicked.connect(self._on_generate_clicked)
        actions_row.addWidget(self._generate_button)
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

        self._apply_settings(GenerateFormState.load())

    def _on_mode_changed(self, key: str) -> None:
        self._roster_card.setVisible(key == "roster")

    # ---- Settings persistence ------------------------------------------------------

    def _apply_settings(self, settings: GenerateFormState) -> None:
        """Populates every field from a loaded `GenerateFormState` snapshot."""
        self._mode_control.setCurrent(settings.mode)
        self._on_mode_changed(settings.mode)
        self._school_name_field.setText(settings.school_name)
        self._exam_name_field.setText(settings.exam_name)
        self._instructions_field.setPlainText(settings.instructions)
        self._question_count_field.setValue(settings.question_count)
        self._option_count_field.setValue(settings.option_count)
        self._sheet_type_field.setCurrentKey(settings.sheet_type)
        self._roster_field.setPath(settings.roster_path)

    def _collect_settings(self) -> GenerateFormState:
        """Reads every field into a fresh `GenerateFormState` snapshot."""
        return GenerateFormState(
            mode=self._mode_control.current() or "anonymous",
            school_name=self._school_name_field.text(),
            exam_name=self._exam_name_field.text(),
            instructions=self._instructions_field.toPlainText(),
            question_count=self._question_count_field.value(),
            option_count=self._option_count_field.value(),
            sheet_type=self._sheet_type_field.currentKey() or "standard",
            roster_path=self._roster_field.path(),
        )

    def _on_generate_clicked(self) -> None:
        self._collect_settings().save()
        # Real sheet-generation logic is wired up separately — this screen only owns
        # form state persistence for now.
