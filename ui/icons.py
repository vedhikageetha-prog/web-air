"""Clean vector SVG icon assets and theme-aware QIcon generator."""

from __future__ import annotations

from functools import lru_cache
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer


APP_LOGO_SVG = """
<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="2.5" y="3.5" width="19" height="17" rx="4" stroke="{accent}" stroke-width="1.8"/>
  <path d="M7 9.5H17M7 13.5H13.5" stroke="{color}" stroke-width="1.7" stroke-linecap="round"/>
  <circle cx="17" cy="14" r="2" fill="{accent}"/>
</svg>
"""

SVG_PATHS: dict[str, str] = {
    "new": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/><path d="M14 3v5h5M12 11v6M9 14h6" stroke="{color}" stroke-width="1.7" stroke-linecap="round"/>',
    "open": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z" stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/>',
    "save": '<path d="M5 3h11l3 3v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z" stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/><path d="M7 3v5h8V3M7 21v-6h10v6" stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/>',
    "save_as": '<path d="M5 3h10l4 4v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z" stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/><path d="M7 3v4.5h7V3M8 16h8M12 12.5v7" stroke="{color}" stroke-width="1.6" stroke-linecap="round"/>',
    "explorer": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z" stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/><path d="M12 11l4 4m0 0h-3m3 0v-3" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
    "undo": '<path d="M9 14L4 9l5-5" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 9h10a5 5 0 0 1 0 10h-2" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>',
    "redo": '<path d="M15 14l5-5-5-5" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M20 9H10a5 5 0 0 0 0 10h2" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>',
    "find": '<circle cx="11" cy="11" r="6.5" stroke="{color}" stroke-width="1.8"/><path d="M16 16l4.5 4.5" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>',
    "theme_dark": '<path d="M20 14.5A8 8 0 0 1 9.5 4 7.5 7.5 0 1 0 20 14.5z" stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/>',
    "theme_light": '<circle cx="12" cy="12" r="4" stroke="{color}" stroke-width="1.7"/><path d="M12 2.5v2.2M12 19.3v2.2M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6" stroke="{color}" stroke-width="1.7" stroke-linecap="round"/>',
    "camera": '<rect x="3" y="6.5" width="13.5" height="11" rx="2.2" stroke="{color}" stroke-width="1.7"/><path d="M16.5 10l4.5-2.5v9L16.5 14" stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/>',
    "settings": '<circle cx="12" cy="12" r="3" stroke="{color}" stroke-width="1.7"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" stroke="{color}" stroke-width="1.5"/>',
    "keyboard": '<rect x="2.5" y="5.5" width="19" height="13" rx="2.5" stroke="{color}" stroke-width="1.7"/><path d="M6.5 9.5h1M10 9.5h1M13.5 9.5h1M17 9.5h1M6.5 13h1M17 13h1M9.5 14.5h5" stroke="{color}" stroke-width="1.7" stroke-linecap="round"/>',
    "minimize": '<path d="M5 12h14" stroke="{color}" stroke-width="1.7" stroke-linecap="round"/>',
    "maximize": '<rect x="5.5" y="5.5" width="13" height="13" rx="1.8" stroke="{color}" stroke-width="1.7"/>',
    "restore": '<rect x="7.5" y="4.5" width="11" height="11" rx="1.5" stroke="{color}" stroke-width="1.6"/><path d="M5.5 8.5v9a1.5 1.5 0 0 0 1.5 1.5h9" stroke="{color}" stroke-width="1.6" stroke-linecap="round"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>',
}


@lru_cache(maxsize=128)
def render_svg_icon(name: str, color: str, size: int = 18, accent: str = "#2563EB") -> QIcon:
    """Render a crisp vector SVG icon tinted with the requested color."""
    if name == "app_logo":
        svg_str = APP_LOGO_SVG.format(color=color, accent=accent)
    else:
        inner = SVG_PATHS.get(name, "")
        svg_str = f'<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">{inner.format(color=color)}</svg>'

    renderer = QSvgRenderer(QByteArray(svg_str.encode("utf-8")))
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(2.0)
    return QIcon(pixmap)
