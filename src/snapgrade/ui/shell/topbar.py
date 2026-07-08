from __future__ import annotations

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout


class Topbar(QFrame):
    def __init__(self, *, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(72)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(28, 0, 28, 0)

        title_block = QVBoxLayout()
        title_block.setSpacing(2)
        self._crumb = QLabel("")
        self._crumb.setObjectName("crumb")
        self._title = QLabel("")
        self._title.setObjectName("pageTitle")
        title_block.addWidget(self._crumb)
        title_block.addWidget(self._title)
        layout.addLayout(title_block)
        layout.addStretch(1)

    def setPage(self, crumb: str, title: str) -> None:
        self._crumb.setText(crumb)
        self._title.setText(title)
