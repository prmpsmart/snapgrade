from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..assets import icon as _icon


class EmptyState(QWidget):
    """Centered icon + title + body — shown wherever a list/table/preview has nothing yet."""

    def __init__(
        self,
        title: str,
        body: str = "",
        *,
        icon_name: str = "fa5s.inbox",
        action: QWidget | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(10)

        glyph = QLabel()
        glyph.setPixmap(_icon(icon_name).pixmap(36, 36))
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(glyph)

        title_label = QLabel(title)
        title_label.setObjectName("emptyTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        if body:
            body_label = QLabel(body)
            body_label.setObjectName("emptyBody")
            body_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            body_label.setWordWrap(True)
            layout.addWidget(body_label)

        if action is not None:
            layout.addWidget(action, alignment=Qt.AlignmentFlag.AlignCenter)


class Banner(QFrame):
    """Inline tone-colored notice. Tones: success/warning/danger (default = info)."""

    _ICONS = {
        "success": "fa5s.check-circle",
        "warning": "fa5s.exclamation-triangle",
        "danger": "fa5s.times-circle",
        "": "fa5s.info-circle",
    }

    def __init__(self, text: str, *, tone: str = "", parent=None) -> None:
        super().__init__(parent)
        if tone:
            self.setProperty("tone", tone)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        glyph = QLabel()
        glyph.setPixmap(_icon(self._ICONS.get(tone, self._ICONS[""])).pixmap(16, 16))
        layout.addWidget(glyph, alignment=Qt.AlignmentFlag.AlignTop)

        label = QLabel(text)
        label.setWordWrap(True)
        layout.addWidget(label, 1)
