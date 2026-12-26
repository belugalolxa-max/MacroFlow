"""Матовое стекло: размытый холст под виджетом, тинт, блик и кромка."""
from PySide6.QtCore import Qt, QObject, QEvent, QPoint, QRect, QRectF
from PySide6.QtGui import QPainter, QPainterPath, QPixmap, QColor, QLinearGradient, QPen
from PySide6.QtWidgets import QGraphicsView, QWidget, QPushButton

class Glass(QObject):
    canvas = None

    def eventFilter(self, obj, e):
        if e.type() == QEvent.Paint and self.canvas and isinstance(obj, QWidget):
            name, parent = obj.objectName(), obj.parentWidget()
            if obj.metaObject().className() == "TitleBar":
                self.capsule(obj)
                return False
            floating = parent is not None and (parent is self.canvas or parent.objectName() == "glassList") \
                and obj.metaObject().className() in ("QPushButton", "QLineEdit")
            if name in ("panel", "tip") or floating:
                self.paint(obj, 12 if name == "panel" else 10 if name == "tip" else 8)
        return False

    def capsule(self, bar):
        """Стеклянная капсула под Run / Stop / Status (холста там нет, размывать нечего)."""
        area = QRect()
        for b in bar.findChildren(QPushButton):
            if b.objectName() not in ("win", "close", "burger") and b.isVisible():
                area = area.united(QRect(b.mapTo(bar, QPoint(0, 0)), b.size()))
        if area.isNull():
            return
        box = QRectF(area).adjusted(-7, -6, 7, 6)
        g = QPainter(bar)
        g.setRenderHint(QPainter.Antialiasing)
        fill = QLinearGradient(box.topLeft(), box.bottomLeft())
        fill.setColorAt(0, QColor(255, 255, 255, 26)); fill.setColorAt(0.5, QColor(255, 255, 255, 8))
        g.setBrush(fill); g.setPen(QPen(QColor(255, 255, 255, 34), 1))
        g.drawRoundedRect(box, box.height() / 2, box.height() / 2)
        g.end()

    def paint(self, w, radius):
        g = QPainter(w)
        g.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        box = QRectF(w.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(box, radius, radius)
        g.setClipPath(path)
        area = QRect(self.canvas.mapFromGlobal(w.mapToGlobal(QPoint(0, 0))), w.size())
        shot = QPixmap(max(1, w.width() // 2), max(1, w.height() // 2))
        shot.fill(QColor("#16181D"))
        p = QPainter(shot)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        QGraphicsView.render(self.canvas, p, QRectF(shot.rect()), area, Qt.IgnoreAspectRatio)
        p.end()
        soft = shot.scaled(max(1, w.width() // 5), max(1, w.height() // 5), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        g.drawPixmap(w.rect(), soft)
        g.fillRect(w.rect(), QColor(26, 30, 38, 165))
        shine = QLinearGradient(0, 0, 0, min(w.height(), 48))
        shine.setColorAt(0, QColor(255, 255, 255, 22)); shine.setColorAt(1, QColor(255, 255, 255, 0))
        g.fillRect(w.rect(), shine)
        g.setBrush(Qt.NoBrush)
        g.setPen(QPen(QColor(255, 255, 255, 28), 1)); g.drawPath(path)
        edge = QLinearGradient(0, 0, w.width(), 0)  # блик по верхней кромке
        for at, alpha in ((0, 0), (0.5, 90), (1, 0)):
            edge.setColorAt(at, QColor(255, 255, 255, alpha))
        g.setPen(QPen(edge, 1)); g.drawLine(radius, 1, w.width() - radius, 1)
        g.end()

glass = Glass()
