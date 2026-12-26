# SPDX-License-Identifier: GPL-3.0-only
"""Monochrome line symbols drawn on a 24-unit grid."""

from functools import lru_cache
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

# A separate, filled silhouette keeps the tray mark readable at 16 pixels.
LOGO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<path fill="#f6f6f6" d="M5 14 17 4h30l12 10v32L46 60H18L5 46Z"/>
<path fill="#181818" d="M17 31C4 23 15 9 25 19L32 17 39 19C49 9 60 23 47 31L44 41 32 51 20 41Z"/>
<path fill="#f6f6f6" d="M20 28 29 32 26 35 21 33ZM44 28 35 32 38 35 43 33ZM28 40H36L32 44Z"/>
<path d="M22 38 11 35M23 41 12 42M42 38 53 35M41 41 52 42" stroke="#181818" stroke-width="2.5" stroke-linecap="round"/></svg>"""

PATHS = {
    "person": "M12 21 4 14V9a3.6 3.6 0 1 1 5-5l3-1 3 1a3.6 3.6 0 1 1 5 5v5ZM7 10l2 1m8-1-2 1m-4 5h2M2 17l5-2m15 2-5-2",
    "fly": "M2 6l8 3 2 10 2-10 8-3-4 8-4 1M6 14l4 1M9 4l3 1 3-1",
    "camera": "M4 6h4l2-3h4l2 3h4a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2ZM16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0M18.5 9h.2",
    "room": "M3 19V5l9-3v20l-9-3ZM12 5h8v14h-8M8.5 12h.3",
    "layers": "M4 5h6l2 3h8v12H4ZM3 5v13m11-14h5v1M8 12h8m-8 4h5",
    "settings": "M4 5h8m5 0h3M4 12h3m5 0h8M4 19h8m5 0h3M17 5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M12 12a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M17 19a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0",
    "eye": "M2 12q10-15 20 0-10 15-20 0ZM16 12a4 4 0 1 1-4-4m3 1h.1",
    "tool": "M14 4a6 6 0 0 0-2 7L3 18l3 3 8-8a6 6 0 0 0 7-7l-4 4-3-3 3-4Z",
    "radar": "M20 7a10 10 0 1 1-7-5m4 1-5 9 9-4M11 7a5.2 5.2 0 1 0 6 6M6 5h.1M8 15h.1",
    "pin": "M13 3l8 8-2 1-2-1-5 6-1 3-7-7 3-1 6-5-1-2ZM7 17l-4 4",
    "min": "M5 14h14",
    "close": "M5.5 5.5l13 13M18.5 5.5l-13 13",
    "reset": "M4 3v6h6M4 9a8.5 8.5 0 1 1 .4 7",
    "heart": "M3.5 13 12 21l8.5-8a5.6 5.6 0 0 0-8-8L12 6l-.5-1a5.6 5.6 0 0 0-8 8ZM6 12h3l2-3 2 6 2-3h3",
    "god": "M12 2 4 5v6q0 7 8 11 8-4 8-11V5ZM8 12l3 3 5-6",
    "bolt": "M14 2 4 14h7l-1 8 10-12h-7Z",
    "food": "M3 12 14 4q6 1 7 8H3v8h18v-2a2 2 0 0 1 0-4v-2M8 16h.1m5 1h.1m0-9h.1",
    "speed": "M3 17a10 10 0 1 1 18 0M12 15l5-7M5 13l1.2.3M7 8l1 1m4-3v1m6 7h1M8 20h8",
    "jump": "M4 20h16M12 16V3M6 9l6-6 6 6M6 15v-3m12 3v-3",
    "reach": "M4 4h5M4 4v5m16 11h-5m5 0v-5M4 4l6 6m10 10-6-6M4 20h5m-5 0v-5M20 4h-5m5 0v5",
    "check": "M4 12l5 5 11-11",
    "link": "M8 9 5 12a5 5 0 0 0 7 7l3-3M9 8l3-3a5 5 0 0 1 7 7l-3 3M8 16l8-8",
    "key": "M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2ZM6 9h.2m3.8 0h.2m3.8 0h.2m3.8 0h.2M6 12h.2m3.8 0h.2m3.8 0h.2m3.8 0h.2M9 15h6",
    "spark": "M11 4Q11 12 3 13q8 1 8 9 1-8 9-9-8-1-9-9ZM18 2v6m-3-3h6",
    "lock": "M5 10h14v11H5ZM8 10V7a4 4 0 0 1 8 0v3M12 14v3",
    "monitor": "M3 4h18v13H3ZM8 21h8m-4 0v-4M6 8h4",
    "flag": "M5 22V3q4-2 8 0t7 0v10q-4 2-7 0t-8 0",
    "clock": "M20.5 13a8.5 8.5 0 1 1-17 0 8.5 8.5 0 0 1 17 0M10 2h4M12 9v5l3 1m3-8 2-2",
    "save": "M4 3h12l4 4v14H4ZM8 3v6h7V3M8 21v-7h8v7",
    "chef": "M6 14a4 4 0 1 1 1-8 5.5 5.5 0 0 1 10 0 4 4 0 1 1 1 8v7H6ZM6 17h12M10 14l-1-3m5 3 1-3",
    "target": "M20 12a8 8 0 1 1-16 0 8 8 0 0 1 16 0M12 1v6m0 10v6M1 12h6m10 0h6M12 12h.1",
    "cube": "M12 2 3 7v10l9 5 9-5V7ZM3 7l9 5 9-5M12 12v10M8 5l9 5v3",
    "bread": "M5 20v-8Q0 9 4 5q8-5 16 0 4 4-1 7v8ZM9 7l-1 3m5-3-1 3m5-3-1 3",
    "cookie": "M12 2a10 10 0 1 0 10 11q-5 0-5-5-5 0-5-6ZM7 9h.5m3 6h.5M7 16h.5M16 16h.5M18 3h.5m2 5h.5",
    "tomato": "M12 7C-2 3 1 23 12 21 23 23 26 3 12 7ZM12 8l-1-6M6 3l6 5 6-5M7 10l5-2 5 2M6 13q0 2 2 3",
    "onion": "M12 2c0 5-9 6-9 12a9 7 0 0 0 18 0c0-6-9-7-9-12ZM12 7Q5 17 12 21M12 7q7 10 0 14M10 3 8 2",
    "crumb": "M2 17l5-6 5 3-1 6H4ZM11 6l5-3 5 3-2 4-6-1ZM16 16l4-1 1 5h-5ZM6 6h.1",
    "unlock": "M12 13a6 6 0 1 0-1-2l-9 8v3h4v-3h3v-3ZM17 7h.2",
    "bottle": "M8 2h8M9 3v5l-4 5v8h14v-8l-4-5V3M5 13h14M10 16l4 3m-4 0 4-3",
    "trap": "M4 18 2 8l6 4 4-8 4 8 6-4-2 10ZM4 21h16M10 15h4",
    "alert": "M3 17h18l-3-4V9a6 6 0 0 0-12 0v4ZM10 21h4M12 2V1",
    "wind": "M3 8h10a3 3 0 1 0-3-3M2 12h16a3 3 0 1 1-3 3M4 16h5a3 3 0 1 1-3 3",
    "grid": "M3 3h7v7H3ZM14 3h7v7h-7ZM3 14h7v7H3ZM14 14h7v7h-7Z",
    "heading": "M12 2 3 21l9-4 9 4Z",
    "arrow": "M5 12h14m-6-6 6 6-6 6",
    "pulse": "M2 12h5l3-8 4 16 3-8h5",
    "players": "M14 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M3 21v-2a7 5 0 0 1 14 0v2M17 4q6 4 0 8m2 3q3 2 3 5",
}


@lru_cache(maxsize=384)
def sprite(name, color, size):
    data = (
        LOGO
        if name == "logo"
        else (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
            f'<path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="1.75" '
            'stroke-linecap="round" stroke-linejoin="round"/></svg>'
        )
    )
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    try:
        renderer = QSvgRenderer(data.encode())
        if not renderer.isValid():
            raise ValueError(name)
        renderer.render(painter)
    finally:
        painter.end()
    pix.setDevicePixelRatio(2)
    return pix
