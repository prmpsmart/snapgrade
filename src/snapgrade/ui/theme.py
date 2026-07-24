"""Design tokens + theme registry.

A theme is one `ThemeTokens` instance. `Theme.stylesheet()` fills the single QSS
template below with those tokens, so adding a new theme is a new token set, never a new
stylesheet to hand-maintain. `ThemeManager.apply("dusk")` swaps the whole app's look.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from string import Template
from typing import Callable

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QWidget


@dataclass(frozen=True)
class ThemeTokens:
    primary: str
    primary_hover: str
    primary_active: str
    primary_soft: str
    on_primary: str
    secondary: str

    bg: str
    surface: str
    surface_alt: str
    border: str
    border_strong: str
    text: str
    text_muted: str
    text_faint: str

    success: str
    success_soft: str
    warning: str
    warning_soft: str
    danger: str
    danger_soft: str
    info: str
    info_soft: str

    sidebar_bg: str
    sidebar_text: str
    sidebar_text_muted: str
    sidebar_active_bg: str
    sidebar_active_text: str
    sidebar_hover_bg: str

    shadow_color: str = "#000000"
    radius_sm: str = "6px"
    radius_md: str = "12px"
    radius_lg: str = "18px"
    radius_pill: str = "999px"
    font_family: str = '-apple-system, "Segoe UI", Helvetica, Arial, sans-serif'
    font_size: str = "10.5pt"


@dataclass(frozen=True)
class Theme:
    key: str
    label: str
    tokens: ThemeTokens
    is_dark: bool = False

    def stylesheet(self) -> str:
        return _TEMPLATE.substitute(**asdict(self.tokens))


class ThemeFactory:
    """Registry of theme builders. `@ThemeFactory.register("key")` on a zero-arg function
    that returns a Theme is all a new theme needs to plug into the app."""

    _builders: dict[str, Callable[[], Theme]] = {}

    @classmethod
    def register(cls, key: str) -> Callable[[Callable[[], Theme]], Callable[[], Theme]]:
        def decorator(builder: Callable[[], Theme]) -> Callable[[], Theme]:
            cls._builders[key] = builder
            return builder

        return decorator

    @classmethod
    def create(cls, key: str) -> Theme:
        return cls._builders[key]()

    @classmethod
    def keys(cls) -> list[str]:
        return list(cls._builders)

    @classmethod
    def labels(cls) -> dict[str, str]:
        return {key: cls.create(key).label for key in cls._builders}


class ThemeManager(QObject):
    changed = Signal(str)

    def __init__(self, app: QApplication, initial: str = "paper") -> None:
        super().__init__(app)
        self._app = app
        self._key = initial

    @property
    def current(self) -> Theme:
        return ThemeFactory.create(self._key)

    def apply(self, key: str | None = None) -> None:
        self._key = key or self._key
        theme = ThemeFactory.create(self._key)
        # Qt6 auto-adapts unstyled widget chrome (e.g. a QScrollArea's viewport) to the
        # OS's light/dark appearance independently of our own QSS — so on a dark-mode
        # system, a light theme like Paper still showed dark patches wherever the
        # stylesheet doesn't reach. Pinning the color scheme to the *theme*, not the
        # OS, makes every widget follow the app's own light/dark choice only.
        QGuiApplication.styleHints().setColorScheme(
            Qt.ColorScheme.Dark if theme.is_dark else Qt.ColorScheme.Light
        )
        self._app.setStyleSheet(theme.stylesheet())
        self._app.setProperty("themeIsDark", theme.is_dark)
        self.changed.emit(self._key)


def set_variant(widget: QWidget, property_name: str, value: str) -> None:
    """Sets a QSS-selectable dynamic property and forces a style repolish.

    Qt caches style results per widget; changing a property that a QSS `[prop="x"]`
    selector depends on has no visible effect until the style is unpolished/repolished.
    """
    widget.setProperty(property_name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


# ============================================================================================
# Built-in themes — 5 original concepts.
# ============================================================================================


@ThemeFactory.register("paper")
def _paper() -> Theme:
    """Light, neutral, exam-paper white. The default."""
    tokens = ThemeTokens(
        primary="#3454D1",
        primary_hover="#2C46B0",
        primary_active="#243890",
        primary_soft="#EAF0FE",
        on_primary="#FFFFFF",
        secondary="#0EA5A5",
        bg="#F5F4F0",
        surface="#FFFFFF",
        surface_alt="#F9F8F4",
        border="#E6E3DA",
        border_strong="#D3CFC0",
        text="#1C1A17",
        text_muted="#635C4E",
        text_faint="#9C9484",
        success="#1F9D55",
        success_soft="#E8F7EE",
        warning="#C77800",
        warning_soft="#FDF1DF",
        danger="#D1453D",
        danger_soft="#FBEAE9",
        info="#3454D1",
        info_soft="#EAF0FE",
        sidebar_bg="#1C1A17",
        sidebar_text="#F5F4F0",
        sidebar_text_muted="#B4AC9C",
        sidebar_active_bg="#3454D1",
        sidebar_active_text="#FFFFFF",
        sidebar_hover_bg="#2A2822",
        shadow_color="#1C1A17",
    )
    return Theme("paper", "Paper", tokens, is_dark=False)


@ThemeFactory.register("graphite")
def _graphite() -> Theme:
    """Dark, cool-gray, professional."""
    tokens = ThemeTokens(
        primary="#5B8DEF",
        primary_hover="#4472D6",
        primary_active="#3860BD",
        primary_soft="#1E2A44",
        on_primary="#0B1220",
        secondary="#38BDBD",
        bg="#14171C",
        surface="#1B1F27",
        surface_alt="#20242D",
        border="#2B303A",
        border_strong="#3A4049",
        text="#E7E9ED",
        text_muted="#9AA1AC",
        text_faint="#666D78",
        success="#3FBE77",
        success_soft="#12271C",
        warning="#E0A639",
        warning_soft="#2C2311",
        danger="#E06462",
        danger_soft="#2C1918",
        info="#5B8DEF",
        info_soft="#182338",
        sidebar_bg="#0B0E13",
        sidebar_text="#E7E9ED",
        sidebar_text_muted="#747B87",
        sidebar_active_bg="#5B8DEF",
        sidebar_active_text="#0B1220",
        sidebar_hover_bg="#171B22",
        shadow_color="#000000",
    )
    return Theme("graphite", "Graphite", tokens, is_dark=True)


@ThemeFactory.register("meadow")
def _meadow() -> Theme:
    """Light, fresh green/teal accent."""
    tokens = ThemeTokens(
        primary="#1E9E6B",
        primary_hover="#188256",
        primary_active="#146945",
        primary_soft="#E4F7EE",
        on_primary="#FFFFFF",
        secondary="#2E86AB",
        bg="#F3F8F5",
        surface="#FFFFFF",
        surface_alt="#EFF6F1",
        border="#DCEAE1",
        border_strong="#C2D9CB",
        text="#122A1F",
        text_muted="#4E6B5C",
        text_faint="#89A395",
        success="#1E9E6B",
        success_soft="#E4F7EE",
        warning="#C58A1E",
        warning_soft="#FBF1DE",
        danger="#C4453F",
        danger_soft="#FAEAE8",
        info="#2E86AB",
        info_soft="#E7F3F8",
        sidebar_bg="#0F2E22",
        sidebar_text="#E7F5EC",
        sidebar_text_muted="#8FBBA3",
        sidebar_active_bg="#1E9E6B",
        sidebar_active_text="#FFFFFF",
        sidebar_hover_bg="#163D2C",
        shadow_color="#0B1F17",
    )
    return Theme("meadow", "Meadow", tokens, is_dark=False)


@ThemeFactory.register("chalkboard")
def _chalkboard() -> Theme:
    """Dark green-black, chalk-white text, amber accent — classroom-nostalgic."""
    tokens = ThemeTokens(
        primary="#E0A82E",
        primary_hover="#C6910F",
        primary_active="#A87A0C",
        primary_soft="#332807",
        on_primary="#1B1600",
        secondary="#5FB3A3",
        bg="#12211B",
        surface="#17281F",
        surface_alt="#1C2E24",
        border="#28392F",
        border_strong="#38493E",
        text="#EDEFEA",
        text_muted="#A6B0A6",
        text_faint="#6E7A6E",
        success="#5FB37E",
        success_soft="#17291E",
        warning="#E0A82E",
        warning_soft="#332807",
        danger="#D97567",
        danger_soft="#331E19",
        info="#5FB3A3",
        info_soft="#17282A",
        sidebar_bg="#0B1712",
        sidebar_text="#EDEFEA",
        sidebar_text_muted="#7E8B7E",
        sidebar_active_bg="#E0A82E",
        sidebar_active_text="#1B1600",
        sidebar_hover_bg="#152119",
        shadow_color="#000000",
    )
    return Theme("chalkboard", "Chalkboard", tokens, is_dark=True)


@ThemeFactory.register("dusk")
def _dusk() -> Theme:
    """Dark navy/plum with a warm coral/gold accent."""
    tokens = ThemeTokens(
        primary="#E8735A",
        primary_hover="#D65D45",
        primary_active="#B94B36",
        primary_soft="#3A2019",
        on_primary="#1A0D09",
        secondary="#E0B84A",
        bg="#181425",
        surface="#201B33",
        surface_alt="#251F3B",
        border="#332C4C",
        border_strong="#453C63",
        text="#EDEAF5",
        text_muted="#A199BC",
        text_faint="#6E6690",
        success="#4FBE8B",
        success_soft="#152A22",
        warning="#E0B84A",
        warning_soft="#2E2712",
        danger="#E8735A",
        danger_soft="#3A2019",
        info="#8C7BE0",
        info_soft="#241F3C",
        sidebar_bg="#0F0C1A",
        sidebar_text="#EDEAF5",
        sidebar_text_muted="#8377A6",
        sidebar_active_bg="#E8735A",
        sidebar_active_text="#1A0D09",
        sidebar_hover_bg="#1B1729",
        shadow_color="#000000",
    )
    return Theme("dusk", "Dusk", tokens, is_dark=True)


# ============================================================================================
# QSS template — selectors target the widget classes defined across ui/widgets/ and ui/shell/
# ============================================================================================

_TEMPLATE = Template(
    """
* { outline: none; font-family: $font_family; }
QWidget { color: $text; font-size: $font_size; }
QMainWindow, #appRoot { background-color: $bg; }
QScrollArea, QAbstractScrollArea, QStackedWidget, QWidget#screenViewport {
  background-color: $bg; border: none;
}
QToolTip { background-color: $text; color: $surface; padding: 6px 10px; border-radius: $radius_sm; }

/* ---- surfaces ---- */
Surface, Panel { background-color: $surface; border: 1px solid $border; border-radius: $radius_md; }
Card { background-color: $surface; border-radius: $radius_lg; }
QLabel#sectionTitle { font-size: 13pt; font-weight: 700; color: $text; }
QLabel#sectionSubtitle { color: $text_muted; font-size: 9.5pt; }
Divider { background-color: $border; max-height: 1px; min-height: 1px; }

/* ---- typography ---- */
Title { font-size: 19pt; font-weight: 800; color: $text; }
Subtitle { font-size: 10.5pt; color: $text_muted; }
Eyebrow { font-size: 8.5pt; font-weight: 700; color: $primary; letter-spacing: 1px; }
Text { color: $text; }
Text[tone="muted"] { color: $text_muted; }
Text[tone="faint"] { color: $text_faint; }
Badge { border-radius: $radius_pill; padding: 2px 10px; font-size: 8.5pt; font-weight: 700; background-color: $primary_soft; color: $primary; }
Badge[tone="success"] { background-color: $success_soft; color: $success; }
Badge[tone="warning"] { background-color: $warning_soft; color: $warning; }
Badge[tone="danger"] { background-color: $danger_soft; color: $danger; }
Badge[tone="info"] { background-color: $info_soft; color: $info; }
Badge[tone="neutral"] { background-color: $surface_alt; color: $text_muted; }

/* ---- buttons ---- */
QPushButton { background: transparent; border: none; }
Button { background-color: $surface; border: 1px solid $border_strong; border-radius: $radius_sm; padding: 8px 16px; font-weight: 600; color: $text; }
Button:hover { border-color: $primary; color: $primary; }
Button:pressed { background-color: $surface_alt; }
Button:disabled { color: $text_faint; border-color: $border; }

PrimaryButton { background-color: $primary; border: none; border-radius: $radius_sm; padding: 9px 20px; font-weight: 700; color: $on_primary; }
PrimaryButton:hover { background-color: $primary_hover; }
PrimaryButton:pressed { background-color: $primary_active; }
PrimaryButton:disabled { background-color: $border; color: $text_faint; }
PrimaryButton[tone="danger"] { background-color: $danger; }
PrimaryButton[tone="danger"]:hover { background-color: $danger; }

OutlinedButton { background-color: transparent; border: 1.5px solid $primary; border-radius: $radius_sm; padding: 8px 18px; font-weight: 700; color: $primary; }
OutlinedButton:hover { background-color: $primary_soft; }
OutlinedButton:pressed { background-color: $primary_soft; }

GhostButton { background: transparent; border: none; border-radius: $radius_sm; padding: 6px 10px; color: $text_muted; font-weight: 600; }
GhostButton:hover { background-color: $surface_alt; color: $text; }

IconButton { background: transparent; border: none; border-radius: $radius_pill; padding: 6px; }
IconButton:hover { background-color: $surface_alt; }
IconButton:pressed { background-color: $border; }
IconButton[tone="danger"]:hover { background-color: $danger_soft; }

Chip { border: 1px solid $border_strong; border-radius: $radius_pill; padding: 5px 14px; font-weight: 600; color: $text_muted; background-color: $surface; }
Chip:hover { border-color: $primary; color: $primary; }
Chip:checked { background-color: $primary; border-color: $primary; color: $on_primary; }

SegmentedControl { background-color: $surface_alt; border: 1px solid $border; border-radius: $radius_sm; }
SegmentedOption { border: none; border-radius: $radius_sm; padding: 8px 18px; font-weight: 700; color: $text_muted; background: transparent; }
SegmentedOption:checked { background-color: $primary; color: $on_primary; }

NavButton { text-align: left; border: none; border-radius: $radius_sm; padding: 12px 14px; color: $sidebar_text; font-weight: 600; font-size: 10.5pt; }
NavButton:hover { background-color: $sidebar_hover_bg; }
NavButton:checked { background-color: $sidebar_active_bg; color: $sidebar_active_text; }

QCheckBox, QRadioButton { spacing: 8px; color: $text; }
QCheckBox::indicator, QRadioButton::indicator { width: 17px; height: 17px; border: 1.5px solid $border_strong; background-color: $surface; }
QCheckBox::indicator { border-radius: 5px; }
QRadioButton::indicator { border-radius: 9px; }
QCheckBox::indicator:hover, QRadioButton::indicator:hover { border-color: $primary; }
QCheckBox::indicator:checked, QRadioButton::indicator:checked { background-color: $primary; border-color: $primary; }

Switch { background-color: $border_strong; border-radius: 12px; }
Switch:checked { background-color: $primary; }

/* ---- inputs ---- */
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDateEdit {
  background-color: $surface; border: 1.5px solid $border; border-radius: $radius_sm;
  padding: 7px 10px; selection-background-color: $primary; selection-color: $on_primary;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus { border-color: $primary; }
QLineEdit:disabled, QComboBox:disabled { background-color: $surface_alt; color: $text_faint; }
QLineEdit[state="invalid"] { border-color: $danger; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow { border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid $text_muted; margin-right: 10px; }
QComboBox QAbstractItemView { background-color: $surface; border: 1px solid $border; border-radius: $radius_sm; selection-background-color: $primary_soft; selection-color: $primary; padding: 4px; outline: none; }

SearchField { background-color: $surface_alt; border: 1.5px solid transparent; border-radius: $radius_pill; padding: 8px 16px; }
SearchField:focus { border-color: $primary; background-color: $surface; }

QLabel#fieldLabel { font-weight: 700; font-size: 9pt; color: $text_muted; }

/* ---- tables ---- */
DataTable, QTableWidget, QTableView {
  background-color: $surface; border: none; gridline-color: transparent;
  selection-background-color: $primary_soft; selection-color: $text; alternate-background-color: $surface_alt;
}
DataTable::item, QTableWidget::item, QTableView::item { padding: 10px 8px; border-bottom: 1px solid $border; }
QHeaderView::section {
  background-color: $surface; color: $text_muted; border: none; border-bottom: 2px solid $border;
  padding: 10px 8px; font-weight: 700; font-size: 9pt;
}
QTableCornerButton::section { background-color: $surface; border: none; }

/* ---- feedback ---- */
EmptyState QLabel#emptyTitle { font-size: 12pt; font-weight: 700; color: $text; }
EmptyState QLabel#emptyBody { color: $text_muted; }
Banner { border-radius: $radius_md; padding: 12px 16px; background-color: $info_soft; }
Banner[tone="success"] { background-color: $success_soft; }
Banner[tone="warning"] { background-color: $warning_soft; }
Banner[tone="danger"] { background-color: $danger_soft; }
QProgressBar { border: none; border-radius: 4px; background-color: $surface_alt; text-align: center; color: transparent; max-height: 6px; }
QProgressBar::chunk { border-radius: 4px; background-color: $primary; }

/* ---- shell ---- */
Sidebar { background-color: $sidebar_bg; }
Sidebar QLabel#brand { color: $sidebar_text; font-size: 13pt; font-weight: 800; }
Sidebar QLabel#brandMark { color: $sidebar_active_bg; font-size: 13pt; font-weight: 800; }
Sidebar QLabel#sectionLabel { color: $sidebar_text_muted; font-size: 8pt; font-weight: 700; letter-spacing: 1px; }
Sidebar Divider { background-color: $sidebar_hover_bg; }
Topbar { background-color: $surface; border-bottom: 1px solid $border; }
Topbar QLabel#crumb { color: $text_muted; font-size: 9.5pt; }
Topbar QLabel#pageTitle { color: $text; font-size: 14pt; font-weight: 800; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: $border_strong; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: $text_faint; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: $border_strong; border-radius: 5px; min-width: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0px; width: 0px; }

QMessageBox { background-color: $surface; }
QMessageBox QPushButton { min-width: 76px; padding: 7px 14px; border-radius: $radius_sm; background-color: $surface_alt; }
"""
)
