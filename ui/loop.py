"""Нить цикла: попап настроек и капсула Chain / Chain & Loop."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QFormLayout, QHBoxLayout, QLabel, QComboBox, QListView, QSpinBox
from ui.i18n import T
from ui.tooltip import tip

MODES = [("inf", "Infinite (∞)"), ("count", "Count (N)"), ("stop", "Until Stop")]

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
        mode.setCurrentIndex(mode.findData(link.loop["mode"]))
        count = QSpinBox(); count.setRange(1, 1000000); count.setValue(link.loop["count"])
        count.setEnabled(link.loop["mode"] == "count")
        delay = QSpinBox(); delay.setRange(0, 3600000); delay.setValue(link.loop["delay"])
        def put(key, value):
            link.loop[key] = value
            count.setEnabled(link.loop["mode"] == "count")
            link.update(); win.save()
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
