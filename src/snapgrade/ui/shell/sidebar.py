from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QLabel, QVBoxLayout

from ..theme import ThemeFactory
from ..widgets import Divider, NavButton, Select


@dataclass(frozen=True)
class NavItem:
    key: str
    label: str
    icon_name: str


NAV_ITEMS = (
    NavItem("generate", "Generate", "fa5s.file-alt"),
    NavItem("grade", "Grade", "fa5s.check-double"),
)


class Sidebar(QFrame):
    navigated = Signal(str)
    themeChanged = Signal(str)

    def __init__(self, *, initial_theme: str = "paper", parent=None) -> None:
        super().__init__(parent)
        self.setFixedWidth(232)
        self._buttons: dict[str, NavButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 22, 16, 16)
        layout.setSpacing(4)

        brand = QLabel("SnapGrade")
        brand.setObjectName("brand")
        layout.addWidget(brand)
        layout.addSpacing(24)

        heading = QLabel("WORKSPACE")
        heading.setObjectName("sectionLabel")
        layout.addWidget(heading)
        layout.addSpacing(4)

        for item in NAV_ITEMS:
            button = NavButton(item.label, item.icon_name)
            button.clicked.connect(
                lambda _checked=False, key=item.key: self.navigated.emit(key)
            )
            self._group.addButton(button)
            layout.addWidget(button)
            self._buttons[item.key] = button

        layout.addStretch(1)
        layout.addWidget(Divider())
        layout.addSpacing(10)

        theme_label = QLabel("THEME")
        theme_label.setObjectName("sectionLabel")
        layout.addWidget(theme_label)
        layout.addSpacing(4)

        self.themeSelect = Select(list(ThemeFactory.labels().items()))
        self.themeSelect.setCurrentKey(initial_theme)
        self.themeSelect.currentIndexChanged.connect(
            lambda _index: self.themeChanged.emit(self.themeSelect.currentKey())
        )
        layout.addWidget(self.themeSelect)

    def setActive(self, key: str) -> None:
        button = self._buttons.get(key)
        if button is not None:
            button.setChecked(True)
