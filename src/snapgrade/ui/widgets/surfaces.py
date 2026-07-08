from __future__ import annotations

from typing import Literal

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .base import elevate


class Surface(QFrame):
    """Bordered, rounded background block. The plain building brick everything else sits on."""


class Card(QFrame):
    """Elevated, padded content section — the standard "page block" container."""

    def __init__(
        self,
        *,
        padding: int = 20,
        spacing: int = 12,
        elevation: str = "sm",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(padding, padding, padding, padding)
        self._layout.setSpacing(spacing)
        if elevation:
            elevate(self, elevation)

    def add(self, widget: QWidget, stretch: int = 0) -> QWidget:
        self._layout.addWidget(widget, stretch)
        return widget

    def addLayout(self, layout) -> None:
        self._layout.addLayout(layout)

    def addStretch(self, stretch: int = 1) -> None:
        self._layout.addStretch(stretch)


class Divider(QFrame):
    def __init__(self, orientation: Literal["h", "v"] = "h", parent=None) -> None:
        super().__init__(parent)
        if orientation == "h":
            self.setFixedHeight(1)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        else:
            self.setFixedWidth(1)
            self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)


class Section(QWidget):
    """A title (+ optional subtitle / trailing action) above a content body.

    `.body` is the QVBoxLayout children get added to — the same header shape every
    top-level screen needs, without re-deriving the header row each time.
    """

    def __init__(
        self,
        title: str,
        subtitle: str = "",
        *,
        action: QWidget | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(14)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        title_block = QVBoxLayout()
        title_block.setSpacing(2)
        title_label = QLabel(title)
        title_label.setObjectName("sectionTitle")
        title_block.addWidget(title_label)
        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setObjectName("sectionSubtitle")
            title_block.addWidget(subtitle_label)
        header.addLayout(title_block)
        header.addStretch(1)
        if action is not None:
            header.addWidget(action)
        outer.addLayout(header)

        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(14)
        outer.addLayout(self.body)
