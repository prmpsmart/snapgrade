from __future__ import annotations

import io
from pathlib import Path

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from snapgrade.sheets import (
    ExamDetails,
    IdentitySpec,
    Mode,
    SheetMockupRenderer,
    SheetSpec,
    SheetType,
    load_roster,
    save_all_as_pdf,
    save_as_pdf,
)

from ..settings import GenerateFormState
from ..widgets import (
    Banner,
    Card,
    Divider,
    EmptyState,
    FieldRow,
    FilePathField,
    FolderPathField,
    PrimaryButton,
    SegmentedControl,
    Section,
    Select,
    Text,
)


def _pil_to_pixmap(image: Image.Image) -> QPixmap:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    pixmap = QPixmap()
    pixmap.loadFromData(buffer.getvalue(), "PNG")
    return pixmap


class GenerateScreen(QWidget):
    """The sheet-generation flow: mode toggle, generation form, an Anonymous batch
    size/starting-ID pair or a Roster import (whichever mode is active), an output
    folder, and a preview of the first rendered sheet. Form values are restored from —
    and saved back to — `GenerateFormState` so the form doesn't reset on every launch."""

    def __init__(self, *, parent=None) -> None:
        super().__init__(parent)
        content = QWidget()
        content.setObjectName("screenViewport")
        outer = QVBoxLayout(content)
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

        self._output_folder_field = FolderPathField(dialog_title="Select output folder")
        form_grid.addWidget(
            FieldRow("Output folder", self._output_folder_field), 4, 0, 1, 2
        )

        form_card.addLayout(form_grid)
        outer.addWidget(form_card)

        self._anonymous_card = Card()
        self._sheet_count_field = QSpinBox()
        self._sheet_count_field.setRange(1, 500)
        self._sheet_count_field.setValue(1)
        self._anonymous_card.add(FieldRow("Number of sheets", self._sheet_count_field))
        self._start_id_field = QLineEdit("1001")
        self._anonymous_card.add(FieldRow("Starting ID", self._start_id_field))
        self._anonymous_card.add(
            Text(
                "Each sheet gets the next sequential ID, encoded in its barcode.",
                tone="muted",
            )
        )
        outer.addWidget(self._anonymous_card)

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

        self._banner_slot = QVBoxLayout()
        self._banner_slot.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(self._banner_slot)
        self._banner: Banner | None = None

        actions_row = QHBoxLayout()
        actions_row.addStretch(1)
        self._generate_button = PrimaryButton("Generate sheets", "fa5s.magic")
        self._generate_button.clicked.connect(self._on_generate_clicked)
        actions_row.addWidget(self._generate_button)
        outer.addLayout(actions_row)

        outer.addWidget(Divider())

        self._preview_card = Card(elevation="")
        self._preview_empty = EmptyState(
            "No sheets generated yet",
            "Fill in the form above and generate to see a preview here.",
            icon_name="fa5s.file-alt",
        )
        self._preview_card.add(self._preview_empty)
        self._preview_caption = Text("", tone="muted")
        self._preview_caption.setVisible(False)
        self._preview_card.add(self._preview_caption)
        self._preview_label = QLabel()
        self._preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_label.setVisible(False)
        self._preview_card.add(self._preview_label, 1)
        outer.addWidget(self._preview_card, 1)

        self._apply_settings(GenerateFormState.load())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)

    def _on_mode_changed(self, key: str) -> None:
        self._roster_card.setVisible(key == "roster")
        self._anonymous_card.setVisible(key != "roster")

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
        self._sheet_count_field.setValue(settings.sheet_count)
        self._start_id_field.setText(settings.start_id)
        self._output_folder_field.setPath(settings.output_folder)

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
            sheet_count=self._sheet_count_field.value(),
            start_id=self._start_id_field.text(),
            output_folder=self._output_folder_field.path(),
        )

    # ---- Feedback --------------------------------------------------------------------

    def _show_banner(self, text: str, *, tone: str) -> None:
        if self._banner is not None:
            self._banner_slot.removeWidget(self._banner)
            self._banner.deleteLater()
        self._banner = Banner(text, tone=tone)
        self._banner_slot.addWidget(self._banner)

    def _show_preview(self, image: Image.Image, total: int) -> None:
        pixmap = _pil_to_pixmap(image).scaledToWidth(
            360, Qt.TransformationMode.SmoothTransformation
        )
        self._preview_label.setPixmap(pixmap)
        self._preview_caption.setText(f"Preview — sheet 1 of {total}")
        self._preview_empty.setVisible(False)
        self._preview_caption.setVisible(True)
        self._preview_label.setVisible(True)

    # ---- Actions -----------------------------------------------------------------

    def _on_generate_clicked(self) -> None:
        settings = self._collect_settings()
        settings.save()

        try:
            identities = self._build_identities(settings)

            if not settings.output_folder:
                raise ValueError("Choose an output folder before generating.")
            output_dir = Path(settings.output_folder)
            output_dir.mkdir(parents=True, exist_ok=True)

            spec = SheetSpec(
                SheetType(settings.sheet_type),
                settings.question_count,
                settings.option_count,
            )
            details = ExamDetails(
                school_name=settings.school_name or ExamDetails().school_name,
                exam_name=settings.exam_name or ExamDetails().exam_name,
                instructions=settings.instructions,
            )

            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self._generate_button.setEnabled(False)
            try:
                images = [
                    SheetMockupRenderer(spec, identity, details=details).render()
                    for identity in identities
                ]
                for identity, image in zip(identities, images):
                    save_as_pdf(image, output_dir / f"{identity.code}.pdf")
                save_all_as_pdf(images, output_dir / "combined.pdf")
            finally:
                self._generate_button.setEnabled(True)
                QApplication.restoreOverrideCursor()
        except (ValueError, OSError) as error:
            self._show_banner(str(error), tone="danger")
            return

        self._show_preview(images[0], len(images))
        self._show_banner(
            f"Generated {len(images)} sheet(s) to {output_dir}.", tone="success"
        )

    def _build_identities(self, settings: GenerateFormState) -> list[IdentitySpec]:
        if settings.mode == "roster":
            if not settings.roster_path:
                raise ValueError(
                    "Import a student roster before generating in Roster mode."
                )
            return load_roster(settings.roster_path)

        try:
            start = int(settings.start_id)
        except ValueError:
            raise ValueError(
                f'"{settings.start_id}" is not a valid starting ID — enter a whole '
                "number."
            ) from None
        return [
            IdentitySpec(mode=Mode.ANONYMOUS, code=str(start + offset))
            for offset in range(settings.sheet_count)
        ]
