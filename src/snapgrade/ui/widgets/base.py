"""Elevation shadow helper shared by every elevated surface (Card, Banner, etc.)."""

from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QWidget

_ELEVATION = {"sm": (16, 0, 3), "md": (28, 0, 8), "lg": (46, 0, 18)}


def elevate(
    widget: QWidget, level: str = "md", color: str = "#0F172A", alpha: int = 36
) -> None:
    if level not in _ELEVATION:
        widget.setGraphicsEffect(None)
        return
    blur, x, y = _ELEVATION[level]
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(x, y)
    tint = QColor(color)
    tint.setAlpha(alpha)
    effect.setColor(tint)
    widget.setGraphicsEffect(effect)
