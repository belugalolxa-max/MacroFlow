from PySide6.QtCore import Qt, QRectF, QTimer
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

class LangSwitch(QWidget):
    """Сегментный переключатель [ English | Русский ]: без выпадающего списка, выбор в один клик."""
    def __init__(self, current, changed):
        super().__init__()
        row = QHBoxLayout(self); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(4)
        self.group = QButtonGroup(self)
        for code, text in (("en", "English"), ("ru", "Русский")):
            b = QPushButton(text, objectName="segment")
            b.setCheckable(True); b.setChecked(code == current); b.setCursor(cur("hand"))
            # отложенно: смена языка пересоздаёт окно настроек вместе с этой кнопкой
            b.clicked.connect(lambda _=False, c=code: c != current and QTimer.singleShot(0, lambda: changed(c)))
            self.group.addButton(b); row.addWidget(b, 1)

class SettingsOverlay(Modal):
    def __init__(self, win, tab=0):
        super().__init__(win, T("Settings"), 580, 400)
        tabs = QTabWidget()
        self.box.addWidget(tabs)
        def page(title):
            w = QWidget(); tabs.addTab(w, T(title)); return QFormLayout(w)
        cfg = win.cfg
        f = page("General")
        f.addRow(T("Language"), LangSwitch(cfg["lang"], lambda code: win.set_cfg("lang", code)))
        f.addRow(T("Start with Windows"), Toggle(cfg["autostart"], lambda v: win.set_cfg("autostart", v)))
        f.addRow(T("Highlight Execution"), Toggle(cfg["highlight"], lambda v: win.set_cfg("highlight", v)))
        f.addRow(T("Show grid"), Toggle(cfg["grid"], lambda v: win.set_cfg("grid", v)))
        size = QSpinBox(minimum=12, maximum=64, value=cfg["step"])
        size.valueChanged.connect(lambda v: win.set_cfg("step", v))
        f.addRow(T("Grid size"), size)
        f = page("Hotkeys")
        key = HotkeyRecorderButton(cfg["stop"], lambda v: win.set_cfg("stop", v))
        f.addRow(T("Panic key"), key)
        f.addRow(T("Record key"), HotkeyRecorderButton(cfg["record"], lambda v: win.set_cfg("record", v)))
        f.addRow(T("Auto-loop recorded chain"), Toggle(cfg["autoloop"], lambda v: win.set_cfg("autoloop", v)))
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
