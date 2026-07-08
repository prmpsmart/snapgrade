"""Icon loading. Wraps qtawesome (MIT-licensed Font Awesome / Material icon sets) behind
one `icon(name)` call so the rest of the app never imports qtawesome directly."""

from __future__ import annotations

import qtawesome as qta
from PySide6.QtGui import QIcon

_CACHE: dict[tuple[str, str], QIcon] = {}


def icon(name: str, color: str = "") -> QIcon:
    key = (name, color)
    cached = _CACHE.get(key)
    if cached is None:
        cached = qta.icon(name, color=color) if color else qta.icon(name)
        _CACHE[key] = cached
    return cached
