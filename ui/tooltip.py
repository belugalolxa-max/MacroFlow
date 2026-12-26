from PySide6.QtCore import Qt, QObject, QTimer, QEvent
from PySide6.QtGui import QColor, QCursor, QGuiApplication
from PySide6.QtWidgets import QWidget, QFrame, QLabel, QHBoxLayout, QVBoxLayout, QGraphicsDropShadowEffect
from ui.icons import pixmap
from ui.i18n import T
from ui.help import desc

class CustomTooltip(QWidget):
    def __init__(self):
        super().__init__(None, Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)
        card = QFrame(objectName="tip")
        shadow = QGraphicsDropShadowEffect(card, blurRadius=22, color=QColor(0, 0, 0, 170))
        shadow.setOffset(0, 4)
        card.setGraphicsEffect(shadow)
        outer.addWidget(card)
        row = QHBoxLayout(card)
        row.setContentsMargins(12, 10, 14, 10)
        row.setSpacing(10)
        bulb = QLabel()
        bulb.setPixmap(pixmap("bulb", "#FACC15", 22))
        row.addWidget(bulb, 0, Qt.AlignTop)
        col = QVBoxLayout()
        self.title, self.body = QLabel(objectName="tipTitle"), QLabel(wordWrap=True)
        self.body.setFixedWidth(250)
        col.addWidget(self.title); col.addWidget(self.body)
        row.addLayout(col)

class Tips(QObject):
    def install(self, app):
        self.view, self.data = CustomTooltip(), None
        self.timer = QTimer(self, singleShot=True, interval=300, timeout=self.show)
        app.installEventFilter(self)

    def schedule(self, data):
        self.hide()
        self.data = data
        self.timer.start()

    def hide(self):
        self.timer.stop()
        self.view.hide()

    def show(self):
        v = self.view
        v.title.setText(T(self.data[0])); v.body.setText(desc(self.data[1]))
        v.body.setMinimumHeight(v.body.heightForWidth(250))
        v.adjustSize()
        cur = QCursor.pos()
        area = (QGuiApplication.screenAt(cur) or QGuiApplication.primaryScreen()).geometry()
        x = cur.x() + 4 if cur.x() + 4 + v.width() <= area.right() else cur.x() - v.width()
        y = cur.y() + 8 if cur.y() + 8 + v.height() <= area.bottom() else cur.y() - v.height()
        v.move(max(area.left(), x), max(area.top(), y))
        v.show()

    def eventFilter(self, obj, e):
        t = e.type()
        if t == QEvent.Enter and getattr(obj, "tip", None):
            self.schedule(obj.tip)
        elif (t == QEvent.Leave and getattr(obj, "tip", None)) or t in (QEvent.MouseButtonPress, QEvent.Wheel, QEvent.WindowDeactivate, QEvent.KeyPress):
            self.hide()
        return t == QEvent.ToolTip

tips = Tips()

def tip(widget, title, text):
    widget.tip = (title, text)
