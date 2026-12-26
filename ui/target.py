"""Селектор Target Window: стеклянный список окон и выбор окна кликом."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QListWidget, QListWidgetItem, QVBoxLayout, QWidget
from core import window
from ui.cursor import cur
from ui.i18n import T
from ui.modal import Dialog
from ui.tooltip import tip

GLOBAL = "All Screen (Global)"

def label(button, target):
    text = (target["title"] or target["exe"]) if target else T(GLOBAL)
    button.setText(button.fontMetrics().elidedText(text, Qt.ElideRight, 150).replace("&", "&&"))

def set_target(win, target):
    """Смена цели пересчитывает сохранённые точки: они продолжают указывать в те же места."""
    canvas = win.canvas
    old, new = window.origin(canvas.target), window.origin(target)
    if old is None or new is None:
        Dialog(win, T("Target Window"), T("Window is closed or minimized"))
        if new is None:
            return
    else:
        for node in canvas.nodes.values():
            p = node.data_["params"]
            moved = window.shift(p, old[0] - new[0], old[1] - new[1])
            for kx, ky in (("x", "y"), ("x2", "y2")):
                if (p.get(kx), p.get(ky)) == (0, 0):  # точку ещё не задавали
                    moved[kx], moved[ky] = 0, 0
            node.data_["params"] = moved
            node.update()
    canvas.target = target
    win.save()
    win.show_target()

class TargetMenu(QFrame):
    node = None

    def __init__(self, win):
        from ui.overlays import button
        super().__init__(win.canvas, objectName="panel")
        self.win = win
        box = QVBoxLayout(self)
        self.items = QListWidget()
        self.items.viewport().setCursor(cur("hand"))
        self.items.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.items.itemClicked.connect(lambda item: self.choose(item.data(Qt.UserRole)))
        box.addWidget(self.items)
        row = QHBoxLayout()
        for text, slot in (("Pick Window", self.pick), ("Refresh list", self.fill)):
            b = button(T(text), lambda *_, f=slot: f())
            tip(b, text, "u:" + text)
            row.addWidget(b)
        box.addLayout(row)
        self.resize(340, 320)
        self.fill()

    def fill(self):
        self.items.clear()
        current = self.win.canvas.target
        rows = [(T(GLOBAL), None)] + [(f"{i['title']}  ·  {i['exe']}", i) for _, i in window.windows()]
        for text, data in rows:
            item = QListWidgetItem(self.items.fontMetrics().elidedText(text, Qt.ElideMiddle, 290), self.items)
            item.setData(Qt.UserRole, data)
            if data == current:
                self.items.setCurrentItem(item)

    def choose(self, target):
        win = self.win
        win.close_popup()
        set_target(win, target)

    def pick(self):
        win = self.win
        win.close_popup()
        win.hide()
        QTimer.singleShot(200, lambda: setattr(win, "window_picker", WindowPicker(win)))

class WindowPicker(QWidget):
    """Почти прозрачный слой на все экраны: клик не доходит до чужого окна. Esc или ПКМ: отмена."""
    def __init__(self, win):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.win = win
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)
        area = QGuiApplication.primaryScreen().virtualGeometry()
        self.setGeometry(area)
        self.show(); self.activateWindow(); self.setFocus()

    def paintEvent(self, _):
        QPainter(self).fillRect(self.rect(), QColor(8, 10, 16, 40))

    def mouseReleaseEvent(self, e):
        self.end(e.button() == Qt.LeftButton)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.end(False)

    def end(self, take):
        self.hide()
        def done():
            h = window.at_cursor() if take else None
            found = window.info(h) if h else None
            self.win.show(); self.win.activateWindow()
            if found:
                set_target(self.win, found)
            self.deleteLater()
        QTimer.singleShot(100, done)
