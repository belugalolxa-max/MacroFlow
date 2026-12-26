import ctypes, math, time
from ctypes import wintypes
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QPixmap, QImage, QGuiApplication, QFont, QFontMetricsF
from PySide6.QtWidgets import QWidget
from core import vision
from ui import fonts
from ui.i18n import T
from ui.nodes import TYPES, NAMES, defaults

FLASH = 0.25  # вспышка после клика, с

def cursor_pos():
    p = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y

def marks(nodes, current=None, key="x"):
    """Все настроенные точки макроса. current и key: точка, которую сейчас переназначают."""
    found = []
    for node in nodes:
        kind, p = node.data_["type"], node.data_["params"]
        if p.get("what") == "Image" or p.get("target") == "Found image":
            continue  # эта нода координаты не использует
        base = defaults(kind)
        for kx, ky, part in (("x", "y", "Start"), ("x2", "y2", "End")):
            mine = node is current and kx == key
            if kx not in base or kx in p.get("unset", []) or (p[kx], p[ky]) == (base[kx], base[ky]):
                continue  # удалена или ещё не задавалась
            found.append(mark(node, p[kx], p[ky], part if "x2" in base else "", mine, kx))
    return found

def mark(node, x, y, part="", mine=False, key="x"):
    kind, p = node.data_["type"], node.data_["params"]
    title = T(NAMES.get(kind, kind))
    if "button" in p:
        title += f" ({T({'Left': 'LMB', 'Right': 'RMB', 'Middle': 'MMB'}.get(p['button'], p['button']))})"
    if part:
        title += f" · {T(part)}"
    info = f"X: {x}, Y: {y}"
    if "color" in p:
        info += f"  {p['color']}"
    return {"x": x, "y": y, "color": TYPES[kind][0], "title": title, "info": info, "mine": mine, "node": node, "key": key}

class Picker(QWidget):
    """finish((точка, область, hex)) при выборе, finish(None) при отмене.
    points: маркеры макроса; place(x, y) возвращает маркер новой точки (None: маркер не ставить);
    remove(маркер) вызывается при клике ПКМ по кружку."""
    def __init__(self, region, finish, points=(), place=None, remove=None):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        arr, self.left, self.top = vision.grab()
        h, w = arr.shape[:2]
        self.shot = QImage(arr.tobytes(), w, h, w * 3, QImage.Format_BGR888).copy()
        self.region, self.finish, self.points, self.place = region, finish, list(points), place
        self.remove = remove
        self.a = self.pa = self.hit = self.result = self.back = None
        self.t0 = time.monotonic()
        self.setMouseTracking(True)
        self.setCursor(Qt.BlankCursor)
        self.setGeometry(QGuiApplication.primaryScreen().virtualGeometry())
        self.timer = QTimer(self, interval=16, timeout=self.tick)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.start()
        self.show(); self.activateWindow(); self.grabKeyboard()

    def local(self, x, y):
        """Пиксель экрана -> точка оверлея (учитывает масштаб Windows)."""
        return QPointF((x - self.left + 0.5) * self.width() / self.shot.width(),
                       (y - self.top + 0.5) * self.height() / self.shot.height())

    def color(self, pt):
        x = max(0, min(pt[0] - self.left, self.shot.width() - 1))
        y = max(0, min(pt[1] - self.top, self.shot.height() - 1))
        return self.shot.pixelColor(x, y).name()

    def tick(self):
        if self.hit and time.monotonic() - self.hit[1] >= FLASH:
            self.hit = None
            return self.end(self.result)
        self.update()

    def end(self, result):
        self.timer.stop(); self.releaseKeyboard(); self.close(); self.deleteLater()
        QTimer.singleShot(60, lambda: self.finish(result))

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and not self.result:
            self.pa = cursor_pos()
            self.a = self.local(*self.pa)

    def mouseReleaseEvent(self, e):
        if self.result:  # уже выбрано, идёт вспышка
            return
        if e.button() == Qt.RightButton:
            under = self.under(self.local(*cursor_pos()))
            if not under:
                return self.end(None)
            self.points.remove(under[-1])  # верхний из наложенных
            if self.remove:
                self.remove(under[-1])
            return self.update()
        if e.button() != Qt.LeftButton or self.pa is None:
            return
        a, b = self.pa, cursor_pos()
        rect = (min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1]))
        self.result = (b, rect, self.color(b))
        if self.region:
            return self.end(self.result)
        if self.place:  # старый маркер этой ноды переезжает на новое место
            self.points = [m for m in self.points if not m["mine"]] + [self.place(*b)]
        self.hit = (self.local(*b), time.monotonic())

    def under(self, pos):
        return [m for m in self.points if math.hypot(*(self.local(m["x"], m["y"]) - pos).toTuple()) <= 11]

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape and not self.result:
            self.end(None)

    def background(self):
        ratio = self.devicePixelRatioF()
        if self.back is None or self.back.size() != self.size() * ratio:
            self.back = QPixmap(self.size() * ratio)
            self.back.setDevicePixelRatio(ratio)
            g = QPainter(self.back)
            g.drawImage(self.rect(), self.shot)
            g.fillRect(self.rect(), QColor(8, 10, 16, 70))
            g.end()
        return self.back

    def card(self, g, anchor, rows, above=False, swatch=None):
        """Тёмная плашка рядом с точкой; rows: [(текст, цвет, жирный)]."""
        items = []
        for text, color, bold in rows:
            f = QFont(fonts.UI)
            f.setPixelSize(12)
            f.setWeight(QFont.DemiBold if bold else QFont.Normal)
            items.append((text, QColor(color), f, QFontMetricsF(f)))
        pad = 22 if swatch else 0
        w = max(m.horizontalAdvance(t) for t, _, _, m in items) + 20 + pad
        h = len(items) * 17 + 12
        x = anchor.x() + 16 if anchor.x() + 16 + w < self.width() else anchor.x() - 16 - w
        y = anchor.y() - 14 - h if above else anchor.y() + 16
        if y < 4:
            y = anchor.y() + 62
        if y + h > self.height() - 4:
            y = anchor.y() - 14 - h - (0 if above else 4)
        g.setPen(QPen(QColor("#2E3442"), 1)); g.setBrush(QColor(27, 30, 38, 242))
        g.drawRoundedRect(QRectF(x, y, w, h), 8, 8)
        if swatch:
            g.setPen(QPen(QColor("#64748B"), 1)); g.setBrush(QColor(swatch))
            g.drawRoundedRect(QRectF(x + 9, y + h / 2 - 7, 14, 14), 4, 4)
        for i, (text, color, f, m) in enumerate(items):
            g.setFont(f); g.setPen(color)
            g.drawText(QPointF(x + 10 + pad, y + 6 + i * 17 + m.ascent()), text)

    def paintEvent(self, _):
        g = QPainter(self)
        g.drawPixmap(0, 0, self.background())
        g.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        now = time.monotonic()
        for i, m in enumerate(self.points):
            center, color = self.local(m["x"], m["y"]), QColor(m["color"])
            wave = ((now - self.t0) / 1.4 + i * 0.17) % 1  # волна расходится и гаснет
            color.setAlphaF(0.75 * (1 - wave))
            g.setPen(QPen(color, 2)); g.setBrush(Qt.NoBrush)
            g.drawEllipse(center, 6 + 9 * wave, 6 + 9 * wave)
            color.setAlphaF(0.3)
            g.setPen(QPen(QColor(0, 0, 0, 170), 1)); g.setBrush(color)
            g.drawEllipse(center, 6, 6)
            color.setAlphaF(1)
            g.setPen(QPen(QColor("white") if m["mine"] else color, 1.5)); g.setBrush(color)
            g.drawEllipse(center, 3, 3)
        x, y = cursor_pos()
        pos = self.local(x, y)
        if self.hit:
            k = min((now - self.hit[1]) / FLASH, 1)
            glow = QColor(self.points[-1]["color"] if self.place else "#7DD3FC")
            glow.setAlphaF(1 - k)
            g.setPen(QPen(glow, 3)); g.setBrush(Qt.NoBrush)
            g.drawEllipse(self.hit[0], 6 + 30 * k, 6 + 30 * k)
            glow.setAlphaF(0.6 * (1 - k))
            g.setPen(Qt.NoPen); g.setBrush(glow)
            g.drawEllipse(self.hit[0], 12, 12)
            return
        if self.region and self.a is not None:
            g.setPen(QPen(QColor("#7DD3FC"), 1)); g.setBrush(QColor(125, 211, 252, 30))
            g.drawRect(QRectF(self.a, pos).normalized())
        for width, shade in ((3.5, QColor(0, 0, 0, 190)), (1.5, QColor("#F8FAFC"))):  # перекрестие 14×14
            g.setPen(QPen(shade, width, Qt.SolidLine, Qt.FlatCap))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                g.drawLine(pos + QPointF(dx * 2, dy * 2), pos + QPointF(dx * 7, dy * 7))
        hexc = self.color((x, y))
        self.card(g, pos, [(f"X: {x}   Y: {y}", "#E2E8F0", True), (hexc.upper(), "#94A3B8", False)], swatch=hexc)
        under = self.under(pos)
        if under:
            rows = []
            for m in under[-4:]:
                rows += [(m["title"] + (f"  ← {T('this node')}" if m["mine"] else ""), m["color"], True), (m["info"], "#E2E8F0", False)]
            if len(under) > 4:
                rows.append((f"+{len(under) - 4}", "#94A3B8", False))
            self.card(g, pos, rows, above=True)
        hint = T("Drag to select an area · Esc or right click to cancel" if self.region else "Click to choose · Esc or right click to cancel")
        if self.points:
            hint += " · " + T("Right click a dot to delete it")
        screen = QGuiApplication.primaryScreen().geometry().translated(-self.geometry().topLeft())
        f = QFont(fonts.UI); f.setPixelSize(12)
        width = QFontMetricsF(f).horizontalAdvance(hint) + 28
        box = QRectF(screen.center().x() - width / 2, screen.top() + 14, width, 28)
        g.setFont(f); g.setPen(QPen(QColor("#2E3442"), 1)); g.setBrush(QColor(27, 30, 38, 225))
        g.drawRoundedRect(box, 14, 14)
        g.setPen(QColor("#E2E8F0")); g.drawText(box, Qt.AlignCenter, hint)
