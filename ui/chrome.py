import ctypes, sys
from ctypes import wintypes
from PySide6.QtCore import Qt, QEvent, QPoint, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QMouseEvent
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from ui.icons import icon
from ui.tooltip import tip
from ui.cursor import cur

TOP = 46  # высота шапки; холст лежит под ней и начинается с y = 0

def allow_popups_in_fullscreen(win):
    """Windows не рисует списки и тултипы поверх полноэкранного OpenGL-окна (QTBUG-41309).
    Рамка 1px, вынесенная за края экрана, отключает этот режим; сама она не видна."""
    if sys.platform != "win32" or not win.isFullScreen():
        return
    user32, hwnd = ctypes.windll.user32, wintypes.HWND(int(win.winId()))
    get, put = user32.GetWindowLongPtrW, user32.SetWindowLongPtrW
    get.argtypes, get.restype = [wintypes.HWND, ctypes.c_int], ctypes.c_ssize_t
    put.argtypes, put.restype = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t], ctypes.c_ssize_t
    style = get(hwnd, -16)  # GWL_STYLE
    if style & 0x00800000:  # WS_BORDER уже стоит
        return
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    put(hwnd, -16, style | 0x00800000)
    user32.SetWindowPos(hwnd, None, rect.left - 1, rect.top - 1, rect.right - rect.left + 2, rect.bottom - rect.top + 2,
                        0x0004 | 0x0010 | 0x0020)  # NOZORDER | NOACTIVATE | FRAMECHANGED

class Grip(QWidget):
    """Невидимая зона изменения размера поверх холста, рисует только рамку 1px."""
    def __init__(self, parent, win, edges):
        super().__init__(parent)
        self.win, self.edges = win, edges
        h, v = bool(edges & (Qt.LeftEdge | Qt.RightEdge)), bool(edges & (Qt.TopEdge | Qt.BottomEdge))
        if h and v:
            shape = Qt.SizeFDiagCursor if bool(edges & Qt.LeftEdge) == bool(edges & Qt.TopEdge) else Qt.SizeBDiagCursor
        else:
            shape = Qt.SizeHorCursor if h else Qt.SizeVerCursor
        self.setCursor(shape)

    def place(self, w, h):
        e, t = self.edges, 5
        left, right, top, bottom = (bool(e & x) for x in (Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge, Qt.BottomEdge))
        x = 0 if left else w - t if right else t
        y = 0 if top else h - t if bottom else t
        self.setGeometry(x, y, t if left or right else w - 2 * t, t if top or bottom else h - 2 * t)

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self.win.windowHandle().startSystemResize(self.edges)

    def paintEvent(self, _):
        g, c, e = QPainter(self), QColor("#2A2E39"), self.edges
        w, h = self.width(), self.height()
        if e & Qt.LeftEdge: g.fillRect(0, 0, 1, h, c)
        if e & Qt.RightEdge: g.fillRect(w - 1, 0, 1, h, c)
        if e & Qt.TopEdge: g.fillRect(0, 0, w, 1, c)
        if e & Qt.BottomEdge: g.fillRect(0, h - 1, w, 1, c)

class TitleBar(QWidget):
    def __init__(self, win, center, burger):
        super().__init__()
        self.win, self.press = win, False
        self.setFixedHeight(TOP)
        self.setAttribute(Qt.WA_TranslucentBackground)  # под шапкой видна сетка холста
        self.setCursor(cur("arrow"))
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 4, 4, 4)
        left, right = QWidget(), QWidget()
        for side in (left, right):
            side.setFixedWidth(200)
        a = QHBoxLayout(left); a.setContentsMargins(0, 0, 0, 0)
        logo = QLabel(); logo.setPixmap(QApplication.windowIcon().pixmap(20, 20))
        name_label = QLabel("MacroFlow")
        a.addWidget(logo); a.addWidget(name_label); a.addStretch()
        b = QHBoxLayout(right); b.setContentsMargins(0, 0, 0, 0); b.setSpacing(2)
        b.addStretch()
        self.max_btn, system, self.canvas, self.held = None, [], None, False
        for ico, slot, name in (("min", win.showMinimized, "win"), ("max", self.toggle, "win"), ("x", win.close, "close")):
            btn = QPushButton(icon=icon(ico), objectName=name)
            btn.setFixedSize(40, 32)
            title = {"min": "Minimize", "max": "Full screen (F11)", "x": "Close"}[ico]
            tip(btn, title, "u:" + title)
            btn.setCursor(cur("hand"))
            btn.clicked.connect(lambda _=False, f=slot: f())
            b.addWidget(btn)
            system.append(btn)
            if ico == "max":
                self.max_btn = btn
        burger.setFixedSize(40, 32)
        self.burger, self.slot = burger, QWidget()  # место под ≡; сама кнопка лежит поверх в Shell
        self.slot.setFixedSize(40, 32)
        b.addWidget(self.slot)
        # блоки, под которые не заезжают ноды; пустые промежутки между ними свободны
        self.groups = [(logo, name_label), tuple(center), (*system, self.slot)]
        row.addWidget(left); row.addStretch()
        for w in center:
            row.addWidget(w)
        row.addStretch(); row.addWidget(right)

    def toggle(self):
        self.win.showNormal() if self.win.isFullScreen() or self.win.isMaximized() else self.win.showFullScreen()

    def forward(self, e):
        """Нода в пустом месте шапки должна браться мышью: событие уходит холсту."""
        QApplication.sendEvent(self.canvas.viewport(), QMouseEvent(
            e.type(), e.position(), e.globalPosition(), e.button(), e.buttons(), e.modifiers()))

    def mousePressEvent(self, e):
        if self.held or self.canvas and self.canvas.node_at(e.position().toPoint()):
            self.held = True
            return self.forward(e)
        self.press = e.button() == Qt.LeftButton

    def mouseMoveEvent(self, e):
        if self.held:
            return self.forward(e)
        if self.press and not self.win.isFullScreen():
            self.press = False
            self.win.windowHandle().startSystemMove()

    def mouseReleaseEvent(self, e):
        if self.held:
            self.held = bool(e.buttons())
            return self.forward(e)
        self.press = False

    def mouseDoubleClickEvent(self, e):
        if self.canvas and self.canvas.node_at(e.position().toPoint()):
            self.held = True
            return self.forward(e)
        if e.button() == Qt.LeftButton:
            self.toggle()

class Shell(QWidget):
    """Холст на всё окно, поверх него прозрачная шапка и зоны изменения размера."""
    def __init__(self, win, title, canvas):
        super().__init__()
        self.win, self.title, self.canvas = win, title, canvas
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.addWidget(canvas)
        title.setParent(self)
        title.canvas = canvas
        title.burger.setParent(self)
        title.slot.installEventFilter(self)
        L, R, T_, B = Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge, Qt.BottomEdge
        self.grips = [Grip(self, win, e) for e in (L, R, T_, B, L | T_, R | T_, L | B, R | B)]
        self.sync()

    def eventFilter(self, obj, e):
        if obj is self.title.slot and e.type() in (QEvent.Move, QEvent.Resize, QEvent.Show):
            self.place_burger()
        return False

    def place_burger(self):
        self.title.burger.move(self.title.slot.mapTo(self, QPoint(0, 0)))
        self.title.burger.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.title.setGeometry(0, 0, self.width(), TOP)
        self.title.raise_()
        self.title.layout().activate()
        self.place_burger()
        for grip in self.grips:
            grip.place(self.width(), self.height())
            grip.raise_()

    def sync(self):
        full = self.win.isFullScreen() or self.win.isMaximized()
        if self.canvas.gl and self.win.isFullScreen():
            QTimer.singleShot(0, lambda: allow_popups_in_fullscreen(self.win))  # после смены состояния Qt
        for grip in self.grips:
            grip.setVisible(not full)
        self.title.max_btn.setIcon(icon("restore" if full else "max"))

    def wheelEvent(self, e):  # колесо над пустой шапкой масштабирует холст
        self.canvas.wheelEvent(e)

    def paintEvent(self, _):
        QPainter(self).fillRect(self.rect(), QColor("#16181D"))
