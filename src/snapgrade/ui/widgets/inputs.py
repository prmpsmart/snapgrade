from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..assets import icon as _icon
from .buttons import OutlinedButton


class FieldRow(QWidget):
    """Label above an input — the standard form-row shape every screen composes from."""

    def __init__(self, label: str, field: QWidget, *, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        label_widget = QLabel(label)
        label_widget.setObjectName("fieldLabel")
        layout.addWidget(label_widget)
        layout.addWidget(field)
        self.field = field


class Select(QComboBox):
    def __init__(
        self, options: list[tuple[str, str]] | None = None, *, parent=None
    ) -> None:
        """`options` is a list of (key, label) pairs, stored as item data."""
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if options:
            for key, label in options:
                self.addItem(label, key)

    def currentKey(self) -> str | None:
        return self.currentData()

    def setCurrentKey(self, key: str) -> None:
        index = self.findData(key)
        if index >= 0:
            self.setCurrentIndex(index)


class SearchField(QLineEdit):
    def __init__(self, placeholder: str = "Search…", *, parent=None) -> None:
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.addAction(_icon("fa5s.search"), QLineEdit.ActionPosition.LeadingPosition)


class _PathInputRow(QWidget):
    """Read-only path display + a caller-supplied Browse button — the shared shape
    behind every "import a file" field. Subclasses decide what the Browse button does.
    """

    pathChanged = Signal(str)

    def __init__(
        self, browse_button: QPushButton, *, placeholder: str = "", parent=None
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self._input = QLineEdit()
        self._input.setReadOnly(True)
        self._input.setPlaceholderText(placeholder)
        layout.addWidget(self._input, 1)
        layout.addWidget(browse_button)

    def path(self) -> str:
        return self._input.text()

    def setPath(self, path: str) -> None:
        self._input.setText(path)
        self.pathChanged.emit(path)


class FilePathField(_PathInputRow):
    """Path input + Browse button that opens a single-file picker — used for roster and
    correction-matrix Excel imports."""

    def __init__(
        self,
        *,
        dialog_title: str = "Select file",
        name_filter: str = "All files (*)",
        browse_label: str = "Browse…",
        placeholder: str = "No file selected",
        parent=None,
    ) -> None:
        button = OutlinedButton(browse_label)
        super().__init__(button, placeholder=placeholder, parent=parent)
        self._dialog_title = dialog_title
        self._name_filter = name_filter
        button.clicked.connect(self._browse)

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, self._dialog_title, "", self._name_filter
        )
        if path:
            self.setPath(path)


class FolderPathField(_PathInputRow):
    """Path input + Browse button that opens a folder picker — used for Generate's
    output folder."""

    def __init__(
        self,
        *,
        dialog_title: str = "Select folder",
        placeholder: str = "No folder selected",
        parent=None,
    ) -> None:
        button = OutlinedButton("Browse…")
        super().__init__(button, placeholder=placeholder, parent=parent)
        self._dialog_title = dialog_title
        button.clicked.connect(self._browse)

    def _browse(self) -> None:
        path = QFileDialog.getExistingDirectory(self, self._dialog_title)
        if path:
            self.setPath(path)


class SaveFileField(_PathInputRow):
    """Path input + Browse button that opens a save-file picker — used for Grade's
    results-export path."""

    def __init__(
        self,
        *,
        dialog_title: str = "Save file",
        name_filter: str = "All files (*)",
        default_name: str = "",
        placeholder: str = "No location selected",
        parent=None,
    ) -> None:
        button = OutlinedButton("Browse…")
        super().__init__(button, placeholder=placeholder, parent=parent)
        self._dialog_title = dialog_title
        self._name_filter = name_filter
        self._default_name = default_name
        button.clicked.connect(self._browse)

    def _browse(self) -> None:
        start = self.path() or self._default_name
        path, _ = QFileDialog.getSaveFileName(
            self, self._dialog_title, start, self._name_filter
        )
        if path:
            self.setPath(path)


class ScanSourceField(_PathInputRow):
    """Path input + Browse button that accepts either a folder of scanned images or a
    single PDF — the one Browse button offers both via a small menu."""

    def __init__(self, *, parent=None) -> None:
        button = OutlinedButton("Browse…")
        super().__init__(button, placeholder="No folder or PDF selected", parent=parent)

        menu = QMenu(button)
        menu.addAction("Choose folder of images…", self._browse_folder)
        menu.addAction("Choose PDF file…", self._browse_pdf)
        button.setMenu(menu)

    def _browse_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select folder of scanned images")
        if path:
            self.setPath(path)

    def _browse_pdf(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select scanned sheets PDF", "", "PDF files (*.pdf)"
        )
        if path:
            self.setPath(path)
