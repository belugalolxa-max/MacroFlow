from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QVBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QPushButton
from ui.i18n import T
from ui.icons import icon
from ui.nodes import TYPES, NAMES, OPPOSITE
from ui.cursor import cur

class QuickAdd(QFrame):
    """Меню новой ноды, когда провод отпущен в пустом месте."""
    def __init__(self, win, node, side, scene_pos):
        super().__init__(win.canvas, objectName="panel")
        self.win, self.node, self.side, self.at = win, node, side, scene_pos
        box = QVBoxLayout(self)
        search = QLineEdit(placeholderText=T("Search nodes..."))
        items = QListWidget()
        box.addWidget(search); box.addWidget(items)
        forward = node.can_out(side)
        for kind, spec in TYPES.items():
            if kind != "Comment" and (not kind.endswith("Trigger") if forward else spec[3]):
                item = QListWidgetItem(icon(spec[1], spec[0]), T(NAMES.get(kind, kind)), items)
                item.setData(Qt.UserRole, kind)
        def filt(text):
            for i in range(items.count()):
                items.item(i).setHidden(text.lower() not in items.item(i).text().lower())
        def first():
            for i in range(items.count()):
                if not items.item(i).isHidden():
                    return self.choose(items.item(i))
        search.textChanged.connect(filt)
        search.returnPressed.connect(first)
        items.itemClicked.connect(self.choose)
        items.viewport().setCursor(cur("hand"))
        self.resize(230, 300)
        QTimer.singleShot(0, search.setFocus)

    def choose(self, item):
        canvas, source, side = self.win.canvas, self.node, self.side
        self.win.close_popup()
        canvas.batching += 1  # нода и связь: один шаг отмены
        other = OPPOSITE[side]
        new = canvas.spawn(item.data(Qt.UserRole), None, self.at)
        canvas.place_node(new, self.at - new.anchor(other))
        if not source.can_out(side) and not new.can_out(other):  # тянули от входа: новая нода — источник
            other = new.side_of(new.outputs()[0])
        canvas.connect_pins(source, side, new, other)
        canvas.batching -= 1
        canvas.commit()

class MacroMenu(QFrame):
    node = None

    def __init__(self, win, name):
        super().__init__(win.canvas, objectName="panel")
        box = QVBoxLayout(self)
        for text, slot in (("Rename", win.rename_macro), ("Delete", win.delete_macro)):
            b = QPushButton(T(text))
            b.setCursor(cur("hand"))
            b.clicked.connect(lambda _=False, f=slot: f(name))
            box.addWidget(b)
