# SPDX-License-Identifier: GPL-3.0-only
"""Original vector artwork for the launcher. All sizes are logical pixels."""

import math
import random
from functools import lru_cache
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPixmap,
    QPainterPath,
    QLinearGradient,
    QRadialGradient,
    QPen,
    QPolygonF,
)
from PySide6.QtSvg import QSvgRenderer

PATHS = {
    "person": "M16 7a4 4 0 1 1-8 0a4 4 0 1 1 8 0M4 21v-2q0-5 8-5t8 5v2Z",
    "fly": "M2 10 22 2l-8 20-3-9-9-3Zm9 3L22 2",
    "camera": "M3 8q0-2 2-2h3l2-3h4l2 3h3q2 0 2 2v10q0 2-2 2H5q-2 0-2-2ZM16 13a4 4 0 1 1-8 0a4 4 0 1 1 8 0",
    "room": "M3 20V9l9-7 9 7v11h-6v-7H9v7ZM1 10l11-9 11 9",
    "layers": "M2 7 12 2l10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5",
    "settings": "M3 6h4m4 0h10M3 12h10m4 0h4M3 18h3m4 0h11M11 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0M17 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0M10 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
    "pin": "M9 3h9m-8 0v6l-4 5v1h14v-1l-4-5V3m-3 12v7",
    "min": "M5 12h14",
    "close": "M5 5l14 14M19 5 5 19",
    "reset": "M4 6v6h6M4 12a8 8 0 1 1 2 6",
    "heart": "M12 21 3.7 12C-2 5 7-1 12 6c5-7 14-1 8.3 6Z",
    "god": "M12 2q4 3 9 3v6q0 7-9 11Q3 18 3 11V5q5 0 9-3Zm0 6v8m-4-4h8",
    "bolt": "M14 2 4 14h7l-1 8 10-12h-7Z",
    "food": "M2 18V9L15 3q6 2 7 6v3a3 3 0 1 0 0 6v2H2ZM2 9h20M10 14a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
    "speed": "M3 19a10 10 0 1 1 18 0M12 15l6-7M5 12h2m5-7v2m5 6h2M4 19h16",
    "jump": "M3 19h18M6 10l6-6 6 6M12 4v12",
    "reach": "M4 4h6M4 4v6m16 10h-6m6 0v-6M4 4l16 16M14 4h6v6M4 14v6h6",
    "plus": "M5 12h14M12 5v14",
    "minus": "M5 12h14",
    "check": "M4 12l5 5L20 6",
    "link": "M8 13a5 5 0 0 0 8 1l4-4a5 5 0 0 0-7-7l-2 2M16 11a5 5 0 0 0-8-1l-4 4a5 5 0 0 0 7 7l2-2",
    "key": "M2 5h20v14H2ZM6 9h.3m3.7 0h.3m3.7 0h.3m3.7 0h.3M6 12h.3m3.7 0h.3m3.7 0h.3m3.7 0h.3M8 15h8",
    "spark": "M10 3q0 9 8 10-8 1-8 9-1-8-8-9 7-1 8-10ZM19 2v6m-3-3h6",
    "lock": "M5 10h14v11H5Zm3 0V7a4 4 0 1 1 8 0v3m-4 4v3",
    "monitor": "M2 4h20v13H2ZM8 21h8m-4 0v-4",
    "eye": "M1 12Q12-4 23 12 12 28 1 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
    "flag": "M5 22V3q4-2 8 0t7 0v11q-4 2-7 0t-8 0",
    "clock": "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 3",
    "save": "M4 3h12l5 5v13H3V3ZM8 3v6h8V3M7 21v-7h10v7",
    "chef": "M6 14a5 5 0 0 1 1-10 6 6 0 0 1 10 0 5 5 0 0 1 1 10v7H6Zm0 3h12",
}
LOGO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">
<defs><linearGradient id="a" x2="1" y2="1"><stop stop-color="#a8f7e6"/><stop offset="1" stop-color="#7fa4ff"/></linearGradient></defs>
<rect width="48" height="48" rx="14" fill="url(#a)"/>
<path fill="#122438" d="M12 23a8 8 0 1 1 12-9 8 8 0 1 1 12 9q-1 6-9 14-3 3-6 0-8-8-9-14"/>
<g fill="#a7f5e7"><circle cx="19" cy="24" r="2"/><circle cx="29" cy="24" r="2"/><path d="M21 31q3-2 6 0l-3 3Z"/></g>
<path d="M15 29 6 27m10 5-8 2m25-5 9-2m-10 5 8 2" stroke="#122438" stroke-width="2" stroke-linecap="round"/></svg>"""


@lru_cache(maxsize=256)
def sprite(name, color, size):
    svg = (
        LOGO
        if name == "logo"
        else (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[name]}" '
            f'fill="none" stroke="{color}" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        )
    )
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    pix.setDevicePixelRatio(2)
    return pix


def glow(p, x, y, r, color):
    g = QRadialGradient(x, y, r)
    g.setColorAt(0, QColor(color))
    g.setColorAt(1, Qt.transparent)
    p.setBrush(g)
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPointF(x, y), r, r)


@lru_cache(maxsize=1)
def panorama():
    w, h = 704, 126
    pix = QPixmap(2 * w, 2 * h)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.scale(2, 2)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    shape = QPainterPath()
    shape.addRoundedRect(QRectF(0, 0, w, h), 15, 15)
    p.setClipPath(shape)
    rng = random.Random(175)
    sky = QLinearGradient(450, 0, 490, 130)
    for k, c in [(0, "#344574"), (0.45, "#5889ad"), (0.8, "#8ee1d1"), (1, "#5669a2")]:
        sky.setColorAt(k, QColor(c))
    p.fillRect(0, 0, w, h, sky)
    glow(p, 573, 64, 115, "#9dc0fff2")
    for i in range(96):
        x, y = rng.randrange(285, 705), rng.randrange(0, 79)
        r = rng.uniform(0.3, 1)
        p.setBrush(QColor(228, 252, 255, rng.randint(130, 250)))
        p.drawEllipse(QPointF(x, y), r, r)
        if i % 16 == 0:
            p.fillRect(QRectF(x - 0.4, y - 3, 0.8, 6), QColor("#d1efff"))
            p.fillRect(QRectF(x - 2, y - 0.4, 4, 0.8), QColor("#d1efff"))
    p.setBrush(QColor("#e2fff6"))
    p.drawEllipse(QPointF(572, 58), 36, 36)
    for x, y in [(486, 23), (503, 30), (460, 38)]:
        ray = QLinearGradient(x, y, x + 50, y - 16)
        ray.setColorAt(0, QColor("#a3e6ffff"))
        ray.setColorAt(1, Qt.transparent)
        p.setPen(QPen(ray, 1))
        p.drawLine(x, y, x + 50, y - 16)
    p.setPen(Qt.NoPen)
    for layer, (color, points) in enumerate(
        [
            ("#6797b8", [72, 70, 59, 72, 57, 70, 78, 53, 72, 84, 90, 73, 82, 54, 76, 50, 67]),
            ("#456f94", [84, 79, 62, 64, 74, 89, 80, 88, 101, 94, 91, 84, 85, 70, 56, 63, 64]),
            ("#2d5274", [90, 76, 81, 73, 86, 100, 96, 109, 116, 114, 99, 94, 91, 80, 84, 74, 76]),
            ("#192f50", [94, 82, 94, 93, 87, 90, 107, 115, 125, 117, 113, 110, 96, 93, 85, 94, 87]),
            ("#101f38", [96, 101, 96, 99, 108, 113, 118, 120, 130, 128, 120, 115, 108, 108, 104, 105, 95]),
        ]
    ):
        pts = [QPointF(300, 130)]
        p.setBrush(QColor(color))
        for x in range(300, 705, 2):
            t = (x - 300) / 26
            i = int(t)
            y = points[i] + (t - i) * (points[i + 1] - points[i]) + rng.uniform(-1.8, 1.8)
            pts.append(QPointF(x, y))
            if layer >= 2 and (x < 505 or x > 647) and rng.random() < 0.48:
                height = (
                    rng.uniform(0.25, 1) * (6 + max(0, x - 646) * 0.21 + max(0, 480 - x) * 0.08) * (layer - 1)
                )
                for j in range(3):
                    top = y - height * (1 - j * 0.23)
                    d = height * (0.1 + 0.033 * j)
                    p.drawPolygon(
                        QPolygonF(
                            [
                                QPointF(x, top),
                                QPointF(x - d, top + height * 0.59),
                                QPointF(x + d, top + height * 0.59),
                            ]
                        )
                    )
        pts.append(QPointF(705, 130))
        p.drawPolygon(QPolygonF(pts))
    # A mouse on a rock, drawn directly in the landscape.
    mouse = """<svg xmlns="http://www.w3.org/2000/svg" width="704" height="126" viewBox="0 0 704 126">
    <g fill="#0c1a30"><path d="M498 126l32-11 6-8 25-4 7-6 21 1 16-3 21 9 19 5 59 1v16Z"/>
    <path d="M582 98Q578 92 576 83L563 78Q573 68 584 68Q595 69 598 80Q617 84 612 99Z"/>
    <circle cx="586" cy="68" r="7"/><circle cx="577" cy="69" r="5"/>
    <path fill="none" stroke="#0c1a30" stroke-width="2.5" stroke-linecap="round" d="M605 96C632 110 640 73 658 88Q667 95 656 97"/>
    <path fill="none" stroke="#0c1a30" stroke-width=".8" d="M569 78l-12-3m12 4-12 1m12 0-9 4"/>
    <circle cx="574" cy="75" r="1.1" fill="#aaffe4"/></g></svg>"""
    QSvgRenderer(mouse.encode()).render(p, QRectF(0, 0, w, h))
    fade = QLinearGradient(0, 0, 555, 0)
    for k, c in [(0, "#202e48"), (0.5, "#243652"), (0.73, "#dc233651"), (1, "#00213751")]:
        fade.setColorAt(k, QColor(c))
    p.fillRect(0, 0, w, h, fade)
    p.end()
    pix.setDevicePixelRatio(2)
    return pix
