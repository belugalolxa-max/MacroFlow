"""Нить цикла: переливание нитей, попап настроек и капсула Chain / Chain & Loop."""
from math import ceil, log
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QFormLayout, QHBoxLayout, QLabel, QComboBox, QListView, QSpinBox
from ui.i18n import T
from ui.tooltip import tip

MODES = [("inf", "Infinite (∞)"), ("count", "Count (N)")]

PERIOD = 240  # px: полный перелив туда и обратно
STEP, CHUNK = 8, 4  # точка каждые 8 px, свой градиент на каждые 4 шага (32 px)
TAIL, PIECES = 56, 7  # световой импульс: длина хвоста и число его долей
FLOW = 90  # px/с на обычных нитях
FAST, SLOW = 160, 35  # px/с в кольце: без задержек и при 2 с и больше

def _wave(*colors):
    """Палитра туда и обратно: начало и конец совпадают, швов нет."""
    return [QColor(c).getRgb()[:3] for c in (*colors, *colors[-2::-1])]

RING = _wave("#00E5FF", "#3B82F6", "#A855F7", "#EC4899")

def loop_speed(ms):
    """Задержка одного круга -> скорость ленты. Логарифм: разница заметна и на 100, и на 1000 мс."""
    k = min(log(max(ms, 50) / 50) / log(2000 / 50), 1)
    return FAST - (FAST - SLOW) * k

def mix(a, b, k):
    return QColor(*(round(x + (y - x) * k) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))

def color_at(wave, distance, flow):
    """Цвет перелива в точке нити; flow растёт — перелив течёт от начального пина к конечному."""
    at = (distance - flow) / PERIOD % 1 * (len(wave) - 1)
    i = min(int(at), len(wave) - 2)
    k = at - i
    return QColor(*(round(a + (b - a) * k) for a, b in zip(wave[i], wave[i + 1])))

def blend(first, second, length):
    """Цвет исходной ноды переходит в цвет целевой по центру нити."""
    a, b = QColor(first), QColor(second)
    def color(distance):
        k = min(max((distance / max(length, 1) - 0.25) * 2, 0), 1)
        return mix(a, b, k * k * (3 - 2 * k))
    return color

def slices(path):
    """(длина, точки, участки). Считается один раз, пока нить не сдвинули."""
    length = path.length()
    count = max(1, ceil(length / STEP))
    points = [path.pointAtPercent(path.percentAtLength(length * i / count)) for i in range(count + 1)]
    parts = []
    for first in range(0, count, CHUNK):
        last = min(first + CHUNK, count)
        part = QPainterPath(points[first])
        for p in points[first + 1:last + 1]:
            part.lineTo(p)
        parts.append((length * first / count, length * last / count, points[first], points[last], part))
    return length, points, parts

def stroke(g, parts, color, width, alpha=255):
    """color(расстояние) -> QColor."""
    cap = Qt.RoundCap if alpha == 255 else Qt.FlatCap  # у полупрозрачных круглые концы дали бы точки на стыках
    for start, end, a, b, part in parts:
        grad = QLinearGradient(a, b)
        for at in (0, 0.5, 1):
            c = color(start + (end - start) * at)
            c.setAlpha(alpha)
            grad.setColorAt(at, c)
        g.setPen(QPen(QBrush(grad), width, Qt.SolidLine, cap, Qt.RoundJoin))
        g.drawPath(part)

def pulse(g, length, points, color, travel):
    """Яркие блики, бегущие от начала к концу: хвост тает, голова почти белая."""
    if length <= 0:
        return
    def point(distance):
        at = distance / length * (len(points) - 1)
        i = min(int(at), len(points) - 2)
        return points[i] + (points[i + 1] - points[i]) * (at - i)
    count = max(1, round(length / 220))
    spacing = (length + TAIL) / count
    white = QColor("white")
    for n in range(count):
        tail = travel % spacing + n * spacing - TAIL
        for i in range(PIECES):
            lo, hi = max(tail + TAIL * i / PIECES, 0), min(tail + TAIL * (i + 1) / PIECES, length)
            if hi <= lo:
                continue
            k = (i + 1) / PIECES
            c = mix(color((lo + hi) / 2), white, 0.85 * k)
            c.setAlpha(round(255 * k))
            g.setPen(QPen(c, 2 + 2.5 * k, Qt.SolidLine, Qt.RoundCap if i == PIECES - 1 else Qt.FlatCap))
            g.drawLine(point(lo), point(hi))

class LoopSettings(QFrame):
    node = None

    def __init__(self, win, link):
        from ui.overlays import button
        super().__init__(win.canvas)
        self.setObjectName("panel")
        self.win, self.link = win, link
        form = QFormLayout(self)
        form.addRow(QLabel(T("Loop Thread")), button("", win.close_popup, ico="x"))
        mode = QComboBox(); mode.setView(QListView())
        for key, label in MODES:
            mode.addItem(T(label), key)
        mode.setCurrentIndex(max(0, mode.findData(link.loop["mode"])))
        count = QSpinBox(); count.setRange(1, 1000000); count.setValue(link.loop["count"])
        count.setEnabled(link.loop["mode"] == "count")
        delay = QSpinBox(); delay.setRange(0, 3600000); delay.setValue(link.loop["delay"])
        def put(key, value):
            link.loop[key] = value
            count.setEnabled(link.loop["mode"] == "count")
            win.canvas.mark_rings(); win.save(("loop", id(link), key))
        mode.currentIndexChanged.connect(lambda _: put("mode", mode.currentData()))
        count.valueChanged.connect(lambda v: put("count", v))
        delay.valueChanged.connect(lambda v: put("delay", v))
        for label, w, key in (("Mode", mode, "Loop Mode"), ("Repeats", count, "Loop Count"), ("Loop Delay (ms)", delay, "Loop Delay")):
            form.addRow(T(label), w)
            for part in (w, form.labelForField(w)):
                tip(part, label, "u:" + key)
        drop = button(T("Delete Loop"), self.delete)
        tip(drop, "Delete Loop", "u:Delete Loop")
        form.addRow(drop)

    def delete(self):
        self.win.close_popup()
        self.win.canvas.remove(self.link)
        self.win.save()

class Capsule(QFrame):
    def __init__(self, canvas):
        from ui.overlays import button
        super().__init__(canvas)
        self.setObjectName("panel")
        self.setAttribute(Qt.WA_NoMousePropagation)
        row = QHBoxLayout(self); row.setContentsMargins(6, 6, 6, 6); row.setSpacing(6)
        self.buttons = []
        for text, ico, loop in (("Chain", "chain", False), ("Chain & Loop", "loop", True)):
            b = button(T(text), lambda *_, v=loop: canvas.chain(v), ico=ico)
            b.setFocusPolicy(Qt.NoFocus)
            tip(b, text, "u:" + text)
            row.addWidget(b); self.buttons.append((b, text))
        self.hide()

    def retranslate(self):
        for b, text in self.buttons:
            b.setText(T(text).replace("&", "&&"))
        self.adjustSize()
