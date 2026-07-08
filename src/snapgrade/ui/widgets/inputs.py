from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QLabel,
    QLineEdit,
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
    def __init__(self, options: list[tuple[str, str]] | None = None, *, parent=None) -> None:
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


class FileDropZone(QFrame):
    """Drag/drop-or-browse upload target. Reused for roster Excel, correction-matrix
    Excel, and scanned-sheet uploads — they differ only in accepted extensions/copy, not
    layout, so callers just pass different title/subtitle/extensions."""

    filesDropped = Signal(list)
    browseClicked = Signal()

    def __init__(
        self,
        title: str,
        subtitle: str = "",
        *,
        extensions: tuple[str, ...] = (),
        browse_label: str = "Browse files",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._extensions = tuple(ext.lower() for ext in extensions)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        glyph = QLabel()
        glyph.setPixmap(_icon("fa5s.cloud-upload-alt", color="").pixmap(32, 32))
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(glyph)

        title_label = QLabel(title)
        title_label.setObjectName("dropTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setObjectName("dropSubtitle")
            subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            subtitle_label.setWordWrap(True)
            layout.addWidget(subtitle_label)

        browse_button = OutlinedButton(browse_label)
        browse_button.clicked.connect(self.browseClicked)
        layout.addWidget(browse_button, alignment=Qt.AlignmentFlag.AlignCenter)

    def _accepts(self, event) -> bool:
        if not self._extensions:
            return True
        urls = event.mimeData().urls()
        return any(url.toLocalFile().lower().endswith(self._extensions) for url in urls)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls() and self._accepts(event):
            self.setProperty("dragActive", "true")
            self.style().unpolish(self)
            self.style().polish(self)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.setProperty("dragActive", "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event: QDropEvent) -> None:
        self.setProperty("dragActive", "false")
        self.style().unpolish(self)
        self.style().polish(self)
        paths = [url.toLocalFile() for url in event.mimeData().urls()]
        self.filesDropped.emit(paths)
