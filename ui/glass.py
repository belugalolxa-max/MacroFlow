"""Стекло без размытия: полупрозрачный тинт, блик и кромка (дёшево на каждом кадре)."""
from PySide6.QtCore import Qt
from PySide6.QtCore import QObject, QEvent, QRectF, QVariantAnimation
from PySide6.QtGui import QPainter, QPainterPath, QColor, QLinearGradient, QPen
from PySide6.QtWidgets import QWidget

class Glass(QObject):
    canvas = None

    def eventFilter(self, obj, e):
        t = e.type()
        if t not in (QEvent.Paint, QEvent.Enter, QEvent.Leave) or not self.canvas or not isinstance(obj, QWidget):
            return False
        name, parent, kind = obj.objectName(), obj.parentWidget(), obj.metaObject().className()
        floating = parent is not None and kind in ("QPushButton", "QLineEdit") and name not in ("win", "close", "burger") \
            and (parent is self.canvas or parent.objectName() == "glassList" or parent.metaObject().className() == "TitleBar")
        if t == QEvent.Paint:
            if name in ("panel", "tip") or floating:
                self.paint(obj, 12 if name == "panel" else 10 if name == "tip" else 8)
        elif floating and kind == "QPushButton":
            self.fade(obj, 1.0 if t == QEvent.Enter else 0.0)
        return False

    def fade(self, w, target):
        """Плавная подсветка при наведении."""
        anim = getattr(w, "glow", None)
        if anim is None:
            anim = w.glow = QVariantAnimation(w, duration=160)
            anim.setStartValue(0.0); anim.setEndValue(0.0)
            anim.valueChanged.connect(lambda _: w.update())
        now = anim.currentValue() or 0.0
        anim.stop()
        anim.setStartValue(float(now)); anim.setEndValue(target)
        anim.start()

    def paint(self, w, radius):
        g = QPainter(w)
        g.setRenderHint(QPainter.Antialiasing)
        box = QRectF(w.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(box, radius, radius)
        g.setClipPath(path)
        # Только векторные заливки: холст под стеклом Qt компонует сам, повторно его не рендерим.
        kind = w.metaObject().className()
        if w.objectName() == "tip":  # отдельное окно поверх всего: без плотной подложки текст не читается
            tint = QColor(24, 28, 36, 235)
        elif kind in ("NodeSettings", "LoopSettings", "QuickAdd", "MacroMenu", "TargetMenu"):  # формы поверх нод
            tint = QColor(24, 28, 36, 215)
        else:
            tint = QColor(24, 28, 36, 55)
        g.fillRect(w.rect(), tint)
        anim = getattr(w, "glow", None)
        if anim is not None and anim.currentValue():
            g.fillRect(w.rect(), QColor(255, 255, 255, round(25 * anim.currentValue())))
        shine = QLinearGradient(0, 0, 0, min(w.height(), 48))
        shine.setColorAt(0, QColor(255, 255, 255, 22)); shine.setColorAt(1, QColor(255, 255, 255, 0))
        g.fillRect(w.rect(), shine)
        g.setBrush(Qt.NoBrush)
        g.setPen(QPen(QColor(255, 255, 255, 38), 1)); g.drawPath(path)
        edge = QLinearGradient(0, 0, w.width(), 0)  # блик по верхней кромке
        for at, alpha in ((0, 0), (0.5, 90), (1, 0)):
            edge.setColorAt(at, QColor(255, 255, 255, alpha))
        g.setPen(QPen(edge, 1)); g.drawLine(radius, 1, w.width() - radius, 1)
        g.end()

glass = Glass()
