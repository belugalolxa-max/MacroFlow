from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import *
from ui.i18n import T
from ui.cursor import cur
from ui.modal import Modal
from ui.keys import HotkeyRecorderButton

class Toggle(QCheckBox):
    def __init__(self, on, changed):
        super().__init__()
        self.setChecked(on); self.setFixedSize(44, 24); self.setCursor(cur("hand"))
        self.toggled.connect(changed)

    def hitButton(self, p):
        return self.rect().contains(p)

    def paintEvent(self, _):
        g = QPainter(self)
        g.setRenderHint(QPainter.Antialiasing); g.setPen(Qt.NoPen)
        g.setBrush(QColor("#38BDF8" if self.isChecked() else "#3a3f4a"))
        g.drawRoundedRect(QRectF(0, 0, 44, 24), 12, 12)
        g.setBrush(QColor("white"))
        g.drawEllipse(QRectF(23 if self.isChecked() else 3, 3, 18, 18))

class SettingsOverlay(Modal):
    def __init__(self, win, tab=0):
        super().__init__(win, T("Settings"), 580, 360)
        tabs = QTabWidget()
        self.box.addWidget(tabs)
        def page(title):
            w = QWidget(); tabs.addTab(w, T(title)); return QFormLayout(w)
        cfg = win.cfg
        f = page("General")
        lang = QComboBox(); lang.setView(QListView()); lang.addItem("English", "en"); lang.addItem("Русский", "ru")
        lang.setCurrentIndex(lang.findData(cfg["lang"]))
        lang.activated.connect(lambda _: win.set_cfg("lang", lang.currentData()))
        f.addRow(T("Language"), lang)
        f.addRow(T("Start with Windows"), Toggle(cfg["autostart"], lambda v: win.set_cfg("autostart", v)))
        f.addRow(T("Show grid"), Toggle(cfg["grid"], lambda v: win.set_cfg("grid", v)))
        size = QSpinBox(minimum=12, maximum=64, value=cfg["step"])
        size.valueChanged.connect(lambda v: win.set_cfg("step", v))
        f.addRow(T("Grid size"), size)
        f = page("Hotkeys")
        key = HotkeyRecorderButton(cfg["stop"], lambda v: win.set_cfg("stop", v))
        f.addRow(T("Panic key"), key)
        f = page("Performance")
        tick = QSpinBox(minimum=1, maximum=1000, value=cfg["tick"])
        tick.valueChanged.connect(lambda v: win.set_cfg("tick", v))
        f.addRow(T("Tick delay, ms"), tick)
        f = page("Import & Export")
        for text, slot in (("Export macro", win.export), ("Import macro", win.import_)):
            b = QPushButton(T(text)); b.setCursor(cur("hand"))
            b.clicked.connect(lambda _=False, s=slot: s())
            f.addRow(b)
        tabs.setCurrentIndex(tab)
