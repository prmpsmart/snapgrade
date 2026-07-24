from __future__ import annotations

import sys

from PySide6.QtCore import QSize
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from .ui.assets import icon
from .ui.shell import AppShell
from .ui.screens import GenerateScreen, GradeScreen
from .ui.theme import ThemeManager


class MainWindow(QWidget):
    def __init__(self, theme_manager: ThemeManager) -> None:
        super().__init__()
        self.setObjectName("appRoot")
        self.setWindowTitle("SnapGrade")
        self.setWindowIcon(icon("fa5s.check-square"))
        self.resize(1360, 840)
        self.setMinimumSize(QSize(1080, 680))

        shell = AppShell(theme_manager)
        shell.register(
            "generate",
            GenerateScreen(),
            crumb="Workspace",
            title="Generate",
        )
        shell.register(
            "grade",
            GradeScreen(),
            crumb="Workspace",
            title="Grade",
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(shell)

        shell.navigate("generate")


def main() -> None:
    app = QApplication(sys.argv)
    theme_manager = ThemeManager(app, initial="paper")
    theme_manager.apply()

    window = MainWindow(theme_manager)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
