from functools import lru_cache
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QCursor, QGuiApplication, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer

# контур, hotX, hotY (в логических px, холст 18×18)
SHAPES = {"arrow": ("M1.7 1.7L13.5 8.6L8.2 9.8L5.6 14.8Z", 1, 1),
          "hand": ("M6 9.5V2.6a1.3 1.3 0 012.6 0V8l4.6 1q1.900.4 1.500 2.400L13.7 16H7.500L3.3 11q0-1.800 2.700-1.500Z", 7, 1),
          "grab": ("M4.500 8q0-2.200 2.200-1.800q1-1.800 2.700-.400q1.800-1.300 2.700.400q2.200-.500 2.200 1.800v4.500q-.9 3.600-4.500 3.600T5 13.500L2.800 10q.4-1.800 1.700-.900Z", 9, 9),
          "cross": ("M9 2v4M9 12v4M2 9h4M12 9h4", 9, 9)}
SIZE = 18

@lru_cache(maxsize=None)
def cur(name):
    d, x, y = SHAPES[name]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}" fill="none" stroke-linejoin="round" stroke-linecap="round">'
           f'<path d="{d}" stroke="#000" stroke-opacity="0.25" stroke-width="4.5"/>'
           f'<path d="{d}" stroke="#000" stroke-opacity="0.5" stroke-width="3"/>'
           f'<path d="{d}" stroke="#0000FF" stroke-opacity="0.45" stroke-width="2.8"/>'
           f'<path d="{d}" stroke="#0000FF" stroke-width="1.7"/></svg>')
    # рисуем в физических пикселях экрана, иначе Windows растягивает курсор при масштабе 125–200%
    screen = QGuiApplication.primaryScreen()
    ratio = screen.devicePixelRatio() if screen else 1
    pm = QPixmap(round(SIZE * ratio), round(SIZE * ratio))
    pm.fill(Qt.transparent)
    g = QPainter(pm)
    QSvgRenderer(QByteArray(svg.encode())).render(g)
    g.end()
    pm.setDevicePixelRatio(ratio)
    return QCursor(pm, x, y)
