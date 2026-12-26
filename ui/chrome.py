from PySide6.QtCore import Qt, QEvent, QPoint
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from ui.icons import icon
from ui.tooltip import tip
from ui.cursor import cur

class TitleBar(QWidget):
    def __init__(self, win, center, burger):
        super().__init__()
        self.win, self.press = win, False
        self.setFixedHeight(46)
        self.setCursor(cur("arrow"))
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 4, 4, 4)
        left, right = QWidget(), QWidget()
        for side in (left, right):
            side.setFixedWidth(200)
        a = QHBoxLayout(left); a.setContentsMargins(0, 0, 0, 0)
        logo = QLabel(); logo.setPixmap(QApplication.windowIcon().pixmap(20, 20))
        a.addWidget(logo); a.addWidget(QLabel("MacroFlow")); a.addStretch()
        b = QHBoxLayout(right); b.setContentsMargins(0, 0, 0, 0); b.setSpacing(2)
        b.addStretch()
        self.max_btn = None
        for ico, slot, name in (("min", win.showMinimized, "win"), ("max", self.toggle, "win"), ("x", win.close, "close")):
            btn = QPushButton(icon=icon(ico), objectName=name)
            btn.setFixedSize(40, 32)
            title = {"min": "Minimize", "max": "Full screen (F11)", "x": "Close"}[ico]
            tip(btn, title, "u:" + title)
            btn.setCursor(cur("hand"))
            btn.clicked.connect(lambda _=False, f=slot: f())
            b.addWidget(btn)
            if ico == "max":
                self.max_btn = btn
        burger.setFixedSize(40, 32)
        self.burger, self.slot = burger, QWidget()  # место под ≡; сама кнопка лежит поверх в Shell
        self.slot.setFixedSize(40, 32)
        b.addWidget(self.slot)
        row.addWidget(left); row.addStretch()
        for w in center:
            row.addWidget(w)
        row.addStretch(); row.addWidget(right)

    def toggle(self):
        self.win.showNormal() if self.win.isFullScreen() or self.win.isMaximized() else self.win.showFullScreen()

    def mousePressEvent(self, e):
        self.press = e.button() == Qt.LeftButton

    def mouseMoveEvent(self, e):
        if self.press and not self.win.isFullScreen():
            self.press = False
            self.win.windowHandle().startSystemMove()

    def mouseReleaseEvent(self, e):
        self.press = False

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.toggle()

class Shell(QWidget):
    """Фон окна, рамка 1px и изменение размера за края."""
    def __init__(self, win, title, canvas):
        super().__init__()
        self.win, self.title = win, title
        self.setMouseTracking(True)
        self.box = QVBoxLayout(self)
        self.box.setSpacing(0)
        self.box.addWidget(title)
        self.box.addWidget(canvas)
        title.burger.setParent(self)
        title.slot.installEventFilter(self)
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
        self.box.activate()
        self.place_burger()

    def sync(self):
        full = self.win.isFullScreen() or self.win.isMaximized()
        self.box.setContentsMargins(*[0 if full else 5] * 4)
        self.title.max_btn.setIcon(icon("restore" if full else "max"))

    def edges(self, p):
        e = Qt.Edges()
        if self.win.isFullScreen() or self.win.isMaximized(): return e
        if p.x() < 8: e |= Qt.LeftEdge
        if p.x() > self.width() - 8: e |= Qt.RightEdge
        if p.y() < 8: e |= Qt.TopEdge
        if p.y() > self.height() - 8: e |= Qt.BottomEdge
        return e

    def mouseMoveEvent(self, ev):
        e = self.edges(ev.position())
        h, v = bool(e & (Qt.LeftEdge | Qt.RightEdge)), bool(e & (Qt.TopEdge | Qt.BottomEdge))
        if h and v:
            shape = Qt.SizeFDiagCursor if bool(e & Qt.LeftEdge) == bool(e & Qt.TopEdge) else Qt.SizeBDiagCursor
        else:
            shape = Qt.SizeHorCursor if h else Qt.SizeVerCursor if v else cur("arrow")
        self.setCursor(shape)

    def mousePressEvent(self, ev):
        e = self.edges(ev.position())
        if ev.button() == Qt.LeftButton and e:
            self.win.windowHandle().startSystemResize(e)

    def paintEvent(self, _):
        g = QPainter(self)
        g.fillRect(self.rect(), QColor("#13151A"))
        if self.win.isFullScreen(): return
        g.setPen(QPen(QColor("#2A2E39"), 1))
        g.drawRect(self.rect().adjusted(0, 0, -1, -1))
