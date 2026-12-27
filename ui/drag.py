"""Перетаскивание ноды из дока на холст с полупрозрачным предпросмотром."""
from PySide6.QtCore import Qt, QEvent, QObject, QPoint, QPointF, QRectF, QTimer, QVariantAnimation
from PySide6.QtGui import QCursor, QPainter
from PySide6.QtWidgets import QApplication, QStyleOptionGraphicsItem, QWidget
from ui.nodes import Node
from ui import physics
from ui.tooltip import tips

THRESHOLD, OPACITY, PAD = 6, 0.55, 10

class Ghost(QWidget):
    """Обычный виджет поверх холста: двигается без изменения сцены, рисуется векторами."""
    def __init__(self, canvas, kind):
        super().__init__(canvas)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setStyleSheet("background:transparent")
        self.node = Node({"id": "ghost", "type": kind, "x": 0, "y": 0, "params": {}})
        self.zoom, self.opacity = 1.0, OPACITY

    def put(self, corner, zoom):
        """corner: левый верхний угол карточки в координатах холста."""
        self.zoom = zoom
        pad = PAD * zoom
        self.resize(round((self.node.W + 2 * PAD) * zoom), round((self.node.H + 2 * PAD) * zoom))
        self.move(round(corner.x() - pad), round(corner.y() - pad))
        self.update()

    def paintEvent(self, _):
        g = QPainter(self)
        g.scale(self.zoom, self.zoom)
        g.translate(PAD, PAD)
        g.setOpacity(self.opacity)
        self.node.paint(g, QStyleOptionGraphicsItem())

    def vanish(self):
        anim = QVariantAnimation(self, duration=180)
        anim.setStartValue(float(self.opacity)); anim.setEndValue(0.0)
        def step(value):
            self.opacity = value
            self.update()
        anim.valueChanged.connect(step)
        anim.finished.connect(self.deleteLater)
        anim.start()

class DockDrag(QObject):
    """Фильтр кнопок дока: сдвиг меньше порога остаётся обычным кликом."""
    def __init__(self, win):
        super().__init__(win)
        self.win, self.start, self.kind, self.ghost, self.pos = win, None, None, None, None

    def eventFilter(self, obj, e):
        t = e.type()
        if self.ghost:
            if t == QEvent.MouseMove:
                self.follow(e.globalPosition().toPoint())
                return True
            if t == QEvent.MouseButtonRelease and e.button() == Qt.LeftButton:
                self.finish(e.globalPosition().toPoint())
                return True
            if t == QEvent.KeyPress:  # пока тащим, Ctrl+Z и Delete не меняют холст
                if e.key() == Qt.Key_Escape:
                    self.cancel()
                return True
            if t == QEvent.Wheel:  # после зума призрак меняет размер
                QTimer.singleShot(0, lambda: self.ghost and self.follow(QCursor.pos()))
            if t == QEvent.WindowDeactivate and obj is self.win:
                self.cancel()
            if t == QEvent.MouseButtonPress:
                return True
            return False
        if getattr(obj, "kind", None) is None:
            return False
        if t == QEvent.MouseButtonPress and e.button() == Qt.LeftButton:
            self.start, self.kind = e.globalPosition().toPoint(), obj.kind
        elif t == QEvent.MouseButtonRelease:
            self.start = None
        elif t == QEvent.MouseMove and self.start and e.buttons() & Qt.LeftButton:
            at = e.globalPosition().toPoint()
            if (at - self.start).manhattanLength() >= THRESHOLD:
                self.begin(obj, at)
                return True
        return False

    def begin(self, button, at):
        button.setDown(False)
        self.start = None
        tips.hide()
        self.win.close_popup()
        self.ghost = Ghost(self.win.canvas, self.kind)
        QApplication.instance().installEventFilter(self)
        QApplication.setOverrideCursor(Qt.ClosedHandCursor)
        self.follow(at)
        self.ghost.show()

    def over_dock(self, at):
        dock = self.win.dock
        return dock.rect().contains(dock.mapFromGlobal(at))

    def follow(self, at):
        canvas, ghost = self.win.canvas, self.ghost
        node, zoom = ghost.node, canvas.transform().m11()
        to_view = canvas.viewportTransform()
        pos = canvas.mapToScene(canvas.viewport().mapFromGlobal(at)) - QPointF(node.W / 2, node.H / 2)
        if canvas.grid:
            step = canvas.step
            pos = QPointF(round(pos.x() / step) * step, round(pos.y() / step) * step)
        rect = QRectF(pos.x(), pos.y(), node.W, node.H)
        rect.translate(physics.clamp_delta([rect], QPointF(), canvas.get_exact_canvas_bounds()))
        self.pos = rect.topLeft() + canvas.eject([rect])  # призрак показывает итоговое место
        q = to_view.map(self.pos)
        ghost.opacity = OPACITY / 2 if self.over_dock(at) else OPACITY  # над доком: отмена
        ghost.put(canvas.viewport().mapTo(canvas, q.toPoint()), zoom)
        ghost.raise_()

    def finish(self, at):
        canvas = self.win.canvas
        inside = canvas.rect().contains(canvas.mapFromGlobal(at))
        if not inside or self.over_dock(at):
            return self.cancel()
        self.follow(at)
        kind, pos = self.kind, self.pos
        self.release().deleteLater()
        canvas.spawn(kind, pos=pos)  # один шаг Ctrl+Z, как при клике

    def cancel(self):
        self.release().vanish()

    def release(self):
        ghost, self.ghost = self.ghost, None
        QApplication.instance().removeEventFilter(self)
        QApplication.restoreOverrideCursor()
        return ghost
