"""Thin QLabel subclasses that exist purely as QSS type-selectors — see ui/theme.py's
QSS template for how each one is actually styled."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel


class Title(QLabel):
    """Page-level heading."""


class Subtitle(QLabel):
    """Muted text under a Title."""


class Eyebrow(QLabel):
    """Small caps-style label above a Title (e.g. a section kicker)."""


class Text(QLabel):
    """Body text. Use `set_variant(widget, "tone", "muted"|"faint")` for de-emphasis."""

    def __init__(self, text: str = "", *, tone: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self.setWordWrap(True)
        if tone:
            self.setProperty("tone", tone)


class Badge(QLabel):
    """Small pill label. Tones: success/warning/danger/info/neutral (default = primary)."""

    def __init__(self, text: str = "", *, tone: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if tone:
            self.setProperty("tone", tone)
