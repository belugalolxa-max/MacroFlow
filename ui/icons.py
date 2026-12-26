from functools import lru_cache
from PySide6.QtCore import Qt, QByteArray
from PySide6.QtGui import QPixmap, QPainter, QIcon
from PySide6.QtSvg import QSvgRenderer

def c(x, y, r): return f'<circle cx="{x}" cy="{y}" r="{r}"/>'
def p(d): return f'<path d="{d}"/>'
MOUSE = '<rect x="6" y="3" width="12" height="18" rx="6"/>'
SVG = {
 "zap": p("M13 2 4 14h7l-1 8 10-13h-7z"), "pixel": p("M4 4h16v16H4zM10 10h4v4h-4z"),
 "window": p("M3 5h18v14H3zM3 9h18"), "click": MOUSE+p("M12 3v7M6 10h12"),
 "move": p("M5 3l14 8-6 2-3 6z"), "drag": c(5,19,2)+c(19,5,2)+p("M7 17 17 7M11 7h6v6"),
 "scroll": MOUSE+p("M12 7v4"), "key": p("M3 6h18v12H3zM7 10h.1M11 10h.1M15 10h.1M8 14h8"),
 "text": p("M5 6V4h14v2M12 4v16M9 20h6"), "clock": c(12,12,9)+p("M12 7v5l3 2"),
 "loop": p("M17 2l4 4-4 4M3 11V9a3 3 0 013-3h15M7 22l-4-4 4-4M21 13v2a3 3 0 01-3 3H3"),
 "branch": c(6,5,2)+c(6,19,2)+c(18,7,2)+p("M6 7v10M18 9c0 5-6 4-11 8"),
 "random": p("M3 6h4l10 12h4M3 18h4L17 6h4M18 3l3 3-3 3M18 15l3 3-3 3"),
 "image": p("M4 4h16v16H4zM4 17l5-5 4 4 3-3 4 4")+c(15,9,1.5),
 "drop": p("M12 3s7 7 7 11a7 7 0 01-14 0c0-4 7-11 7-11z"),
 "sound": p("M4 9h4l5-4v14l-5-4H4zM17 9a4 4 0 010 6"), "stop": p("M6 6h12v12H6z"),
 "chain": p("M9 15l6-6M11 6l1-1a5 5 0 017 7l-1 1M13 18l-1 1a5 5 0 01-7-7l1-1"), "play": p("M7 4l12 8-12 8z"), "plus": p("M12 5v14M5 12h14"), "x": p("M6 6l12 12M18 6 6 18"),
 "process": p("M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4"),
 "idle": p("M20 14.5A8 8 0 019.5 4a8 8 0 1010.5 10.5zM15 4h5l-5 5h5"),
 "spiral": p("M12 12a1.5 1.5 0 011.5 1.5c0 3-5 3-5-1 0-5 8-6 9 0s-4 9-9 7.500S3 14 4 9s6-7 10-6"),
 "colorclick": p("M9 9l11 4-5 2-2 5zM9 3v2M3 9h2M4.5 4.500L6 6M14 4.500L12.500 6M6 12.500L4.500 14"),
 "spam": p("M3 9h11v11H3zM7 15h3M13 3l-2 4M18 5l-3 3M21 11l-4 1"),
 "keywait": p("M3 9h18v11H3zM8 16h8M9 3h6M9 6h6"), "switch": p("M3 12h6M9 12l6-7h6M9 12h12M9 12l6 7h6"),
 "cooldown": p("M12 3a9 9 0 109 9M12 7v5l3 3M16 3.900l1.500 1M20 8l.5 1"),
 "count": p("M4 8h12v12H4zM8 8V4h12v12h-4M8 14h4M10 12v4"),
 "camera": p("M3 7h4l2-3h6l2 3h4v13H3z")+c(12,13,4), "media": p("M4 5l10 7-10 7zM18 5v14M21 9v6"),
 "http": c(12,12,9)+p("M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"),
 "pencil": p("M4 20l1-4.500L16 4.500a2.100 2.100 0 013.500 3.500L8.500 19zM14 6.500l3.500 3.500"),
 "trash": p("M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5"),
 "folder": p("M3 6h6l2 2h10v11H3z"), "file": p("M6 3h8l4 4v14H6zM14 3v4h4"),
 "menu": p("M4 6h16M4 12h16M4 18h16"), "left": p("M15 6l-6 6 6 6"), "right": p("M9 6l6 6-6 6"),
 "timer": c(12,13,8)+p("M12 9v4l2 2M9 2h6"), "hold": MOUSE+p("M12 8v8M9 13l3 3 3-3"),
 "release": MOUSE+p("M12 16V8M9 11l3-3 3 3"), "relative": p("M12 3v18M3 12h18M9 6l3-3 3 3M18 9l3 3-3 3"),
 "clip": p("M9 4H6v17h12V4h-3M9 3h6v4H9z"), "var": p("M7 4C3 8 3 16 7 20M17 4c4 4 4 12 0 16M9 9l6 6M15 9l-6 6"),
 "sub": p("M4 4h10v6M10 14v6h10V10H10z"), "wait": p("M6 3h12M6 21h12M7 3c0 6 10 12 10 18M17 3c0 6-10 12-10 18"),
 "ocr": p("M3 8V4h4M17 4h4v4M21 16v4h-4M7 20H3v-4M8 9h8M12 9v7"), "launch": p("M14 4h6v6M20 4l-9 9M19 14v6H4V5h6"),
 "bell": p("M6 17v-6a6 6 0 0112 0v6l2 2H4zM10 22h4"),
 "min": p("M6 12h12"), "max": '<rect x="6" y="6" width="12" height="12" rx="2.5"/>', "restore": '<rect x="5" y="9" width="10" height="10" rx="2.5"/>'+p("M9 6.5A2 2 0 0111 5h5a3 3 0 013 3v5a2 2 0 01-1.5 2"),
 "bulb": p("M9 18h6M10 21h4M12 3a6 6 0 00-3.5 11c.6.5.5 1.5.5 1.5h6s-.1-1 .5-1.5A6 6 0 0012 3z"),
 "target": c(12,12,8)+p("M12 2v5M12 17v5M2 12h5M17 12h5"), "dot": c(12,12,5),
}

def source(name, color, fill="none"):
    return QByteArray(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="{fill}" stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{SVG[name]}</svg>'.encode())

@lru_cache(maxsize=None)
def renderer(name, color="#ffffff"):
    """Для рисования прямо на холсте: вектор остаётся чётким при любом масштабе."""
    return QSvgRenderer(source(name, color))

@lru_cache(maxsize=None)
def pixmap(name, color="#e6e8ec", size=48, fill="none"):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    g = QPainter(pm)
    QSvgRenderer(source(name, color, fill)).render(g)
    g.end()
    return pm

def icon(name, color="#e6e8ec", fill="none"):
    return QIcon(pixmap(name, color, 48, fill))
