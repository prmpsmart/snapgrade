from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QStackedWidget, QVBoxLayout, QWidget

from ..theme import ThemeManager
from .sidebar import Sidebar
from .topbar import Topbar


class AppShell(QWidget):
    """Sidebar + topbar + a QStackedWidget content area. `navigate(key)` swaps the
    visible page and keeps the sidebar's checked state in sync."""

    def __init__(self, theme_manager: ThemeManager, *, parent=None) -> None:
        super().__init__(parent)
        self._pages: dict[str, QWidget] = {}
        self._page_meta: dict[str, tuple[str, str]] = {}

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.sidebar = Sidebar(initial_theme=theme_manager.current.key)
        self.sidebar.navigated.connect(self.navigate)
        self.sidebar.themeChanged.connect(theme_manager.apply)
        outer.addWidget(self.sidebar)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)

        self.topbar = Topbar()
        right.addWidget(self.topbar)

        self.stack = QStackedWidget()
        self.stack.setObjectName("screenViewport")
        right.addWidget(self.stack, 1)

        outer.addLayout(right, 1)

    def register(self, key: str, widget: QWidget, *, crumb: str, title: str) -> None:
        self._pages[key] = widget
        self._page_meta[key] = (crumb, title)
        self.stack.addWidget(widget)

    def navigate(self, key: str) -> None:
        widget = self._pages.get(key)
        if widget is None:
            return
        self.stack.setCurrentWidget(widget)
        self.sidebar.setActive(key)
        crumb, title = self._page_meta[key]
        self.topbar.setPage(crumb, title)
