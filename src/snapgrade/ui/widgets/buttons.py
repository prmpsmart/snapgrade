from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QCheckBox, QHBoxLayout, QPushButton, QWidget

from ..assets import icon as _icon


class Button(QPushButton):
    def __init__(self, text: str = "", icon_name: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if icon_name:
            self.setIcon(_icon(icon_name))
            self.setIconSize(QSize(16, 16))


class PrimaryButton(Button):
    """The one call-to-action per screen: solid brand fill."""


class OutlinedButton(Button):
    """Secondary action: brand-colored outline, transparent fill."""


class GhostButton(Button):
    """Tertiary/low-emphasis action: no border until hovered."""


class IconButton(QPushButton):
    def __init__(
        self,
        icon_name: str,
        *,
        size: int = 20,
        tooltip: str = "",
        tone: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIcon(_icon(icon_name))
        self.setIconSize(QSize(size, size))
        if tooltip:
            self.setToolTip(tooltip)
        if tone:
            self.setProperty("tone", tone)


class NavButton(QPushButton):
    """Checkable, icon+label sidebar entry. Group siblings under one QButtonGroup for
    single-selection nav behaviour."""

    def __init__(self, text: str, icon_name: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if icon_name:
            self.setIcon(_icon(icon_name))
            self.setIconSize(QSize(18, 18))


class Chip(QPushButton):
    """A checkable filter pill."""

    def __init__(self, text: str, parent=None) -> None:
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class Switch(QCheckBox):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class SegmentedOption(QPushButton):
    """One option inside a SegmentedControl. Styled purely via QSS `:checked` state."""

    def __init__(self, text: str, parent=None) -> None:
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class SegmentedControl(QWidget):
    """A row of mutually-exclusive options (e.g. Anonymous / Roster mode) — the
    checkable-pill-group pattern used anywhere a screen needs a small enum toggle."""

    changed = Signal(str)

    def __init__(self, options: list[tuple[str, str]], *, parent=None) -> None:
        """`options` is a list of (key, label) pairs; the first is selected by default."""
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, SegmentedOption] = {}

        for index, (key, label) in enumerate(options):
            button = SegmentedOption(label)
            if index == 0:
                button.setChecked(True)
            button.clicked.connect(lambda _checked=False, k=key: self.changed.emit(k))
            self._group.addButton(button)
            layout.addWidget(button)
            self._buttons[key] = button

    def setCurrent(self, key: str) -> None:
        button = self._buttons.get(key)
        if button is not None:
            button.setChecked(True)

    def current(self) -> str | None:
        for key, button in self._buttons.items():
            if button.isChecked():
                return key
        return None
