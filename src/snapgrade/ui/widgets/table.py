from __future__ import annotations

from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget


class DataTable(QTableWidget):
    """Styled QTableWidget — the shared shape for the results table and any preview
    (roster, correction matrix) that needs a read-only grid of imported rows."""

    def __init__(self, headers: list[str], *, parent=None) -> None:
        super().__init__(0, len(headers), parent)
        self.setHorizontalHeaderLabels(headers)
        self.verticalHeader().setVisible(False)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setShowGrid(False)
        # Stretch alone forces every column to the same width regardless of its
        # header/content length, clipping longer headers (e.g. "Flagged
        # (Ambiguous)") — size each column to its content first, then stretch only
        # the last one to absorb any remaining width.
        self.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.horizontalHeader().setStretchLastSection(True)
