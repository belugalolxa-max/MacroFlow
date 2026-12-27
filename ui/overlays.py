import json, os, re, shutil, sys, time
from copy import deepcopy
from pathlib import Path
import keyboard
from PySide6.QtCore import Qt, QTimer, Signal, QPointF, QPoint, QEvent, QPropertyAnimation, QStandardPaths, QSize, QTranslator, QLibraryInfo, QRect
from PySide6.QtGui import QCursor, QShortcut, QKeySequence
from PySide6.QtWidgets import *
from core import vision
from core.engine import Engine
from core import window
from ui import target
from ui.drag import DockDrag
from ui.canvas import Canvas
from ui.glass import glass
from ui import record
from ui.keys import HotkeyRecorderButton
from core.hotkeys import clean, has_mouse, is_pressed
from ui.loop import LoopSettings
from ui.nodes import Link
from ui.nodes import TYPES, NAMES
from ui.picker import Picker, marks, mark
from ui.icons import icon
from ui.tooltip import tip, tips
from ui import i18n
from ui.i18n import T
from ui.cursor import cur
from ui.settings import SettingsOverlay
from ui.modal import Dialog, FileDialog, NewMacroDialog
from core import templates
from ui.quick import QuickAdd, MacroMenu
from ui.chrome import TitleBar, Shell, TOP

ROOT = Path(sys.executable if getattr(sys, "frozen", False) else sys.argv[0]).resolve().parent
MACROS, IMAGES, CONFIG = ROOT / "macros", ROOT / "images", ROOT / "settings.json"
TEMPLATES = Path(sys._MEIPASS) / "templates" if getattr(sys, "frozen", False) else MACROS / "templates"

STYLE = """
*{color:#f2f4f8;font-family:"@UI";font-size:13px}
#tip{background:transparent;border:0;border-radius:10px}
#tipTitle{font-weight:600}
QMenu{background:#1f2228}
#modal{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba(52,59,74,245),stop:0.25 rgba(30,34,43,245));border:1px solid rgba(255,255,255,35);border-top-color:rgba(255,255,255,70);border-radius:12px}
QPushButton,QLineEdit,QSpinBox,QComboBox{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba(255,255,255,24),stop:1 rgba(255,255,255,8));border:1px solid rgba(255,255,255,35);border-radius:7px;padding:6px 10px}
QPushButton:hover{background:rgba(255,255,255,25);border-color:rgba(255,255,255,80)}
QPushButton:pressed{background:rgba(255,255,255,8);border-color:rgba(0,229,255,110)}
QPushButton:checked{background:rgba(255,255,255,36);border-color:rgba(255,255,255,110)}
#panel{background:transparent;border:0;border-radius:12px}
TitleBar>QPushButton,TitleBar>QPushButton:hover,Canvas>QPushButton,Canvas>QPushButton:hover,#glassList>QPushButton,#glassList>QPushButton:hover,Canvas>QLineEdit{background:transparent;border:0}
#glassList>QPushButton:checked{background:rgba(255,255,255,36);border:1px solid rgba(255,255,255,90)}
#panel QToolButton{background:transparent;border:0;padding:5px 3px}
#panel QToolButton:hover{background:rgba(255,255,255,24);border-radius:7px}
#panel QToolButton:checked{border-bottom:2px solid white}
QSpinBox,QDoubleSpinBox{font-family:"@MONO"}
QAbstractSpinBox QLineEdit,QComboBox QLineEdit{background:transparent;border:0;padding:0}
QComboBox{padding-right:28px}
QComboBox::drop-down{subcontrol-origin:border;subcontrol-position:center right;width:28px;border:0;background:transparent}
QComboBox::down-arrow{image:url("@ASSETS/ui/chevron-down.svg");width:14px;height:14px}
QSpinBox,QDoubleSpinBox{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba(255,255,255,24),stop:1 rgba(255,255,255,8));border:1px solid rgba(255,255,255,28);border-radius:7px;padding:6px 26px 6px 10px}
QAbstractSpinBox::up-button{subcontrol-origin:border;subcontrol-position:top right;width:24px;height:15px;border:0;background:transparent;border-top-right-radius:7px}
QAbstractSpinBox::down-button{subcontrol-origin:border;subcontrol-position:bottom right;width:24px;height:15px;border:0;background:transparent;border-bottom-right-radius:7px}
QAbstractSpinBox::up-button:hover,QAbstractSpinBox::down-button:hover{background:#343843}
QAbstractSpinBox::up-arrow{image:url("@ASSETS/ui/chevron-up.svg");width:11px;height:11px}
QAbstractSpinBox::down-arrow{image:url("@ASSETS/ui/chevron-down.svg");width:11px;height:11px}
QCheckBox::indicator{width:16px;height:16px;border:1px solid #475063;border-radius:5px;background:#1B1E26}
QCheckBox::indicator:hover{border-color:#94A3B8}
QCheckBox::indicator:checked{background:#2563EB;border-color:#2563EB;image:url("@ASSETS/ui/check.svg")}
QScrollBar:vertical{background:transparent;border:0;margin:0;width:6px}
QScrollBar:horizontal{background:transparent;border:0;margin:0;height:6px}
QScrollBar::handle{background:rgba(148,163,184,64);border:0;border-radius:3px}
QScrollBar::handle:hover{background:rgba(148,163,184,128)}
QScrollBar::handle:vertical{min-height:28px}
QScrollBar::handle:horizontal{min-width:28px}
QScrollBar::add-line,QScrollBar::sub-line{height:0px;width:0px;border:0;background:none}
QScrollBar::add-page,QScrollBar::sub-page{background:none}
QAbstractScrollArea::corner{background:transparent;border:0}
QListWidget{background:transparent;border:0}
QComboBoxPrivateContainer{background:#1B1E26;border:0}
QComboBox QAbstractItemView{background-color:#1B1E26;border:1px solid #2E3442;color:#E2E8F0;selection-background-color:#2563EB;selection-color:#E2E8F0;outline:0;padding:2px}
QComboBox QAbstractItemView::item{min-height:26px;padding:2px 8px;color:#E2E8F0}
QComboBox QAbstractItemView::item:hover,QComboBox QAbstractItemView::item:selected{background-color:#2563EB}
QListWidget::item{padding:5px}
QListWidget::item:hover{background:#343843}
#segment{background:rgba(255,255,255,14);border:1px solid rgba(255,255,255,35);padding:6px 10px}
#segment:hover{background:rgba(255,255,255,30)}
#segment:checked{background:#3B82F6;border-color:#60A5FA;color:#FFFFFF;font-weight:600}
#danger{background:#DC2626;border-color:#EF4444}
#danger:hover{background:#EF4444;border-color:#FCA5A5}
#rowIcon{background:transparent;border:0;border-radius:6px;padding:0}
#rowIcon:hover{background:#343843}
#burger,#win,#close{background:transparent;border:0;border-radius:8px;padding:0}
QTabWidget::pane{border:0}
QTabBar::tab{padding:7px 12px;background:transparent}
QTabBar::tab:selected{border-bottom:2px solid #38BDF8}
#burger:hover,#win:hover{background:#2A2E39}
#close:hover{background:rgba(239,68,68,0.85)}
"""

def button(text, slot, parent=None, cls=QPushButton, ico=None):
    b = cls(parent)
    if ico:
        b.setIcon(icon(ico))
    b.setText(text)
    b.clicked.connect(lambda *_: slot())
    b.setCursor(cur("hand"))
    b.setFocusPolicy(Qt.TabFocus)
    return b

class RowIcon(QPushButton):
    """Значок в строке макроса: полупрозрачный, под курсором яркий."""
    def __init__(self, name, hover, slot, parent):
        super().__init__(parent, objectName="rowIcon")
        self.idle, self.over = icon(name, "#6b7280"), icon(name, hover)
        self.setIcon(self.idle)
        self.setIconSize(QSize(15, 15))
        self.setFixedSize(24, 24)
        self.setCursor(cur("hand"))
        self.setFocusPolicy(Qt.TabFocus)
        self.clicked.connect(lambda *_: slot())

    def enterEvent(self, e):
        self.setIcon(self.over)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.setIcon(self.idle)
        super().leaveEvent(e)

class TypeSwitch(QWidget):
    """◀ тип (сколько) ▶ : листает типы нод в выделении, колесо тоже."""
    def __init__(self, panel, text):
        super().__init__()
        self.panel = panel
        row = QHBoxLayout(self); row.setContentsMargins(0, 0, 0, 0)
        left = button("", lambda: panel.cycle(-1), ico="left")
        right = button("", lambda: panel.cycle(1), ico="right")
        label = QLabel(text, alignment=Qt.AlignCenter)
        for w, title in ((left, "Previous type"), (label, "Selected type"), (right, "Next type")):
            tip(w, title, "u:" + title)
        row.addWidget(left); row.addWidget(label, 1); row.addWidget(right)

    def wheelEvent(self, e):
        if e.angleDelta().y():
            self.panel.cycle(-1 if e.angleDelta().y() > 0 else 1)
        e.accept()

class NodeSettings(QFrame):
    def __init__(self, win, node):
        super().__init__(win.canvas)
        self.setObjectName("panel")
        self.win, self.node = win, node
        kind, p = node.data_["type"], node.data_["params"]
        picked = win.canvas.picked()
        self.batch = node in picked and len(picked) > 1
        self.groups = {}
        for n in sorted(picked, key=lambda n: (n.y(), n.x())) if self.batch else [node]:
            self.groups.setdefault(n.data_["type"], []).append(n)
        self.targets = self.groups[kind]
        count = " " + T("({})").format(len(self.targets)) if self.batch else ""
        name = T(NAMES.get(kind, kind)) + count
        form = QFormLayout(self)
        close = button("", win.close_popup, ico="x")
        if len(self.groups) > 1:
            head = QHBoxLayout()
            head.addWidget(TypeSwitch(self, name), 1); head.addWidget(close)
            form.addRow(head)
        else:
            form.addRow(QLabel(f"{T('Node Settings')} ({name})"), close)
        for key, label, default, *extra in TYPES[kind][4]:
            extra = extra[0] if extra else None
            if key in ("hotkey", "key", "combo"):
                w = HotkeyRecorderButton(p[key], lambda v, k=key: self.put(k, v))
            elif extra == "pick":
                w = button(T("Pick"), self.pick, ico="target")
            elif extra == "pick2":
                w = button(T("Pick"), lambda: self.pick("x2", "y2"), ico="target")
            elif extra == "eyedrop":
                w = button(T("Pick"), self.eyedrop, ico="drop")
            elif extra == "region":
                w = QWidget()
                row = QHBoxLayout(w); row.setContentsMargins(0, 0, 0, 0)
                row.addWidget(button(T("Select") if not p[key] else f"{p[key][2]}×{p[key][3]}", self.region))
                row.addWidget(button(T("Full screen"), lambda: self.put("region", None, True)))
            elif extra == "image":
                w = QWidget()
                row = QHBoxLayout(w); row.setContentsMargins(0, 0, 0, 0)
                row.addWidget(button(T("Capture"), self.capture))
                row.addWidget(button(T("File…"), self.browse))
            elif extra == "macro":
                w = QComboBox(); w.setView(QListView()); w.addItems([""] + sorted(f.stem for f in MACROS.glob("*.json") if f.stem != win.name)); w.setCurrentText(p[key])
                w.currentTextChanged.connect(lambda v, k=key: self.put(k, v))
            elif extra:
                w = QComboBox(); w.setView(QListView())
                for v in extra:
                    w.addItem(T(v), v)
                w.setCurrentIndex(extra.index(p[key]))
                w.currentIndexChanged.connect(lambda i, k=key, o=extra: self.put(k, o[i]))
            elif isinstance(default, int):
                w = QSpinBox(); w.setRange(-100000, 3600000)
                if key not in ("x", "y", "x2", "y2", "dx", "dy", "value", "n"):
                    w.setMinimum(1 if key == "confidence" or (key, kind) == ("count", "Mouse Click") else 0)
                if key in ("cps", "step", "times", "seconds"):
                    w.setMinimum(1)
                if key in ("confidence", "cps"):
                    w.setMaximum(100 if key == "confidence" else 200)
                w.setValue(p[key])
                w.valueChanged.connect(lambda v, k=key: self.put(k, v))
            else:
                w = QLineEdit(p[key])
                w.textChanged.connect(lambda v, k=key: self.put(k, v))
            mixed = len({json.dumps(n.data_["params"].get(key)) for n in self.targets}) > 1
            form.addRow(T(label) + ("  ≠" if mixed else ""), w)
            tip(w, label, "f:" + key)
            tip(form.labelForField(w), "Values differ" if mixed else label, "u:Values differ" if mixed else "f:" + key)
        copy, drop = button(T("Duplicate") + count, self.duplicate), button(T("Delete") + count, self.delete)
        tip(copy, "Duplicate", "u:Duplicate")
        tip(drop, "Delete", "u:Delete")
        form.addRow(copy, drop)

    def cycle(self, step):
        kinds = list(self.groups)
        if len(kinds) < 2:
            return
        node = self.groups[kinds[(kinds.index(self.node.data_["type"]) + step) % len(kinds)]][0]
        QTimer.singleShot(0, lambda: self.win.switch_settings(self, node))

    def put(self, key, value, reopen=False):
        for n in self.targets:  # меняется только это поле: остальные (в том числе X/Y) у каждой ноды свои
            n.data_["params"][key] = deepcopy(value)
            if key in ("x", "y", "x2", "y2"):
                self.assigned("x2" if key.endswith("2") else "x", n)
            n.update()
        self.win.save((key, tuple(n.data_["id"] for n in self.targets)))
        if reopen:
            self.win.open_settings(self.node, self.pos())

    def assigned(self, kx, node):
        p = node.data_["params"]
        if kx in p.get("unset", []):
            p["unset"] = [k for k in p["unset"] if k != kx]

    def spread(self, **values):
        for n in self.targets:
            n.data_["params"].update(deepcopy(values))
            n.update()

    def choose(self, region, done, key=None):
        """key: какую точку переназначаем ("x" или "x2"); None: пипетка или область."""
        win, node = self.win, self.node
        others = list(win.canvas.nodes.values())
        ox, oy = window.origin(win.canvas.target) or (0, 0)
        points = marks(others, node, key)
        for m in points:
            m["x"], m["y"] = m["x"] + ox, m["y"] + oy
        def put_mark(x, y):
            m = mark(node, x - ox, y - oy, part, True)
            m["x"], m["y"] = x, y
            return m
        part = {"x": "Start", "x2": "End"}.get(key, "") if node.data_["type"] == "Mouse Drag" else ""
        place = put_mark if key else None
        tips.hide()
        def remove(m):
            p, kx = m["node"].data_["params"], m["key"]
            p[kx] = p["y" if kx == "x" else "y2"] = 0
            p["unset"] = sorted({*p.get("unset", []), kx})  # движок пропустит ноду, а не кликнет в (0, 0)
            m["node"].update()
            win.canvas.changed.emit()
        win.close_popup()
        win.hide()
        def finish(result):
            win.show(); win.activateWindow()
            if result:
                done(*result)
                win.canvas.changed.emit()
                node.update()
                win.open_settings(node, win.canvas.mapFromScene(node.pos() + QPointF(node.W, 0)))
        QTimer.singleShot(200, lambda: setattr(win, "picker", Picker(region, finish, points, place, remove)))

    def pick(self, kx="x", ky="y"):
        def done(point, rect, color):
            ox, oy = window.origin(self.win.canvas.target) or (0, 0)
            self.spread(**{kx: point[0] - ox, ky: point[1] - oy})
            for n in self.targets:
                p = n.data_["params"]
                self.assigned(kx, n)
                if "target" in p:
                    p["target"] = "Coords"
                if "color" in p:
                    p["color"] = color
                n.update()
        self.choose(False, done, kx)

    def eyedrop(self):
        def done(point, rect, color):
            self.spread(color=color)
        self.choose(False, done)

    def region(self):
        def done(point, rect, color):
            if rect[2] > 4 and rect[3] > 4:
                ox, oy = window.origin(self.win.canvas.target) or (0, 0)
                self.spread(region=[rect[0] - ox, rect[1] - oy, rect[2], rect[3]])
        self.choose(True, done)

    def capture(self):
        def done(point, rect, color):
            if rect[2] > 4 and rect[3] > 4:
                path = str(IMAGES / f"{time.time_ns()}.png")
                vision.save(path, rect)
                self.spread(image=path)
        self.choose(True, done)

    def browse(self):
        win, node, at = self.win, self.node, self.pos()
        reopen = lambda: win.open_settings(node, at - QPoint(12, 0))
        def done(path):
            self.spread(image=path)
            win.save()
            reopen()
        FileDialog(win, T("Image"), IMAGES, (".png", ".jpg", ".jpeg", ".bmp"), done, cancelled=reopen)

    def duplicate(self):
        canvas = self.win.canvas
        self.win.close_popup()
        canvas.scene().clearSelection()
        for n in self.targets:
            n.setSelected(True)
        canvas.duplicate()

    def delete(self):
        canvas = self.win.canvas
        self.win.close_popup()
        canvas.scene().clearSelection()
        for n in self.targets:
            n.setSelected(True)
        canvas.remove_selected()

class MainWindow(QMainWindow):
    hotkey = Signal(object)

    def __init__(self):
        super().__init__()
        MACROS.mkdir(exist_ok=True); IMAGES.mkdir(exist_ok=True)
        self.cfg = {"stop": "F8", "tick": 10, "autostart": False, "lang": "en", "grid": True, "step": 24, "record": "f9", "autoloop": False, "opengl": True, "highlight": True}
        if CONFIG.exists():
            self.cfg.update(json.loads(CONFIG.read_text("utf-8")))
        i18n.set_language(self.cfg["lang"])
        self.status_text, self.qt_translator = "Idle", QTranslator(self)
        self.panel = None
        self.setWindowTitle("MacroFlow")
        self.setCursor(cur("arrow"))
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowMinMaxButtonsHint)
        self.resize(1344, 756)
        self.last_size = None
        self.canvas, self.engine, self.name, self.popup = Canvas(self.cfg["opengl"]), Engine(), None, None
        c = self.canvas

        self.search = QLineEdit(c, placeholderText="Search macros...")
        self.search.textChanged.connect(lambda _: self.refresh())
        self.listing = QWidget(c)
        self.listing.setStyleSheet("background:transparent")
        self.list_layout = QVBoxLayout(self.listing)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.new_btn = button("New Macro", self.new_macro, c, ico="plus")
        self.run_btn = button("Run", self.run, c, ico="play")
        self.stop_btn = button("Stop", self.stop_macro, c, ico="stop")
        self.state_width = 360
        self.state = QPushButton("Status: Idle", c)
        self.recorder = None
        self.rec_btn = button("Record", self.toggle_record, c, ico="dot")
        self.rec_btn.setIcon(icon("dot", "#EF4444", "#EF4444"))
        self.burger = button("", self.options, c, ico="menu")
        self.burger.setIconSize(QSize(18, 18))
        self.burger.setObjectName("burger")
        self.state.setMaximumWidth(220)
        self.state.setMinimumWidth(80)
        self.target_btn = button("", self.target_menu, c)
        self.target_btn.setMaximumWidth(180)
        tip(self.target_btn, "Target Window", "u:Target Window")
        self.title = TitleBar(self, (self.rec_btn, self.run_btn, self.stop_btn, self.state, self.target_btn), self.burger)
        self.shell = Shell(self, self.title, c)
        self.setCentralWidget(self.shell)
        self.zones = []
        c.hud = self.hud_rects
        QShortcut(QKeySequence("F11"), self, self.title.toggle)
        glass.canvas = c
        self.listing.setObjectName("glassList")
        QApplication.instance().installEventFilter(glass)
        self.build_dock()
        for w, title in ((self.search, "Search macros..."), (self.new_btn, "New Macro"), (self.run_btn, "Run"), (self.stop_btn, "Stop"), (self.rec_btn, "Record"), (self.state, "Status"), (self.burger, "Settings")):
            tip(w, title, "u:" + title)
        self.retranslate_ui()

        self.setMinimumSize(1000, 640)
        self.last_hot = 0
        QApplication.instance().installEventFilter(self)
        c.changed.connect(self.save)
        self.engine.loader = self.read
        self.engine.shots = ROOT / "screenshots"
        self.tray = QSystemTrayIcon(QApplication.windowIcon(), self)
        self.tray.show()
        self.engine.notify.connect(lambda t: self.tray.showMessage("MacroFlow", t))
        self.anim = QPropertyAnimation(self.scroll.horizontalScrollBar(), b"value", self)
        self.anim.setDuration(220)
        c.changed.connect(self.drop_orphan)
        c.settings.connect(self.open_settings)
        c.dropped.connect(self.quick_add)
        self.engine.active.connect(self.on_active)
        self.engine.status.connect(self.set_status)
        self.hotkey.connect(self.on_hotkey)
        if not list(MACROS.glob("*.json")):
            self.write("Auto Farm", {"nodes": [{"id": "start", "type": "Trigger", "x": 0, "y": 0, "params": {}}], "links": []})
        self.load(sorted(MACROS.glob("*.json"))[0].stem)

    def build_dock(self):
        self.dock = QFrame(self.canvas)
        self.dock.setObjectName("panel")
        v = QVBoxLayout(self.dock)
        tabs, self.icons = QHBoxLayout(), QHBoxLayout()
        self.cats = ["All", "Triggers", "Mouse", "Keyboard", "Logic", "Vision", "System"]
        self.cat_buttons = []
        tabs.addWidget(button("", lambda: self.category(self.cat - 1), cls=QToolButton, ico="left"))
        for i, name in enumerate(self.cats):
            b = button(name, lambda i=i: self.category(i), cls=QToolButton)
            b.setCheckable(True)
            tip(b, name, "t:" + name)
            self.cat_buttons.append(b); tabs.addWidget(b)
        tabs.addWidget(button("", lambda: self.category(self.cat + 1), cls=QToolButton, ico="right"))
        v.addLayout(tabs)
        self.icons.setSpacing(8)
        self.icons.setContentsMargins(0, 0, 0, 0)
        self.icons.setAlignment(Qt.AlignLeft)
        strip = QWidget()
        strip.setLayout(self.icons)
        self.scroll = QScrollArea(widgetResizable=True, frameShape=QFrame.NoFrame)
        self.scroll.setWidget(strip)
        self.scroll.setFixedSize(760, 84)
        self.scroll.setStyleSheet("QScrollArea,QScrollArea>QWidget>QWidget{background:transparent}")
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        bar = self.scroll.horizontalScrollBar()
        row = QHBoxLayout()
        self.card_step = 126
        row.addWidget(button("", lambda: self.slide(-3 * self.card_step), cls=QToolButton, ico="left"))
        row.addWidget(self.scroll)
        row.addWidget(button("", lambda: self.slide(3 * self.card_step), cls=QToolButton, ico="right"))
        v.addLayout(row)
        self.spawners = {}
        self.dock_drag = DockDrag(self)
        for kind, spec in TYPES.items():
            b = button(NAMES.get(kind, kind).replace(" ", "\n", 1), lambda k=kind: self.canvas.spawn(k), cls=QToolButton)
            b.setIcon(icon(spec[1], spec[0]))
            b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            b.setFixedHeight(80)
            tip(b, NAMES.get(kind, kind), "n:" + kind)
            b.kind = kind
            b.installEventFilter(self.dock_drag)
            b.setStyleSheet("font-size:10px")
            self.spawners[kind] = b; self.icons.addWidget(b)
        self.category(0)

    def slide(self, delta):
        bar, step = self.scroll.horizontalScrollBar(), self.card_step
        base = self.anim.endValue() if self.anim.state() == QPropertyAnimation.Running else bar.value()
        self.anim.stop()
        self.anim.setStartValue(bar.value())
        self.anim.setEndValue(max(0, min(bar.maximum(), round((base + delta) / step) * step)))  # всегда по краю карточки
        self.anim.start()

    def category(self, i):
        self.cat = i % len(self.cats)
        for n, b in enumerate(self.cat_buttons):
            b.setChecked(n == self.cat)
        for kind, b in self.spawners.items():
            b.setVisible(self.cat == 0 or TYPES[kind][2] == self.cats[self.cat])
        self.scroll.horizontalScrollBar().setValue(0)
        if self.isVisible():
            QTimer.singleShot(0, self.place)

    def hud_rects(self):
        """Прямоугольники видимых панелей в координатах viewport холста."""
        if not self.isVisible() or not hasattr(self, "dock"):
            return []
        origin = self.canvas.viewport().mapTo(self, QPoint(0, 0))
        rects = []
        for group in (*self.title.groups, (self.search,), (self.listing,), (self.new_btn,), (self.dock,)):
            area = QRect()
            for w in group:
                if w.isVisibleTo(self) and w.height() > 0:
                    area = area.united(QRect(w.mapTo(self, QPoint(0, 0)) - origin, w.size()))
            if not area.isEmpty():
                rects.append(area)
        return rects

    def place(self):
        w, h = self.canvas.width(), self.canvas.height()
        self.search.setGeometry(16, TOP + 16, 196, 34)
        self.listing.setGeometry(16, TOP + 62, 196, self.listing.sizeHint().height())
        self.new_btn.setGeometry(16, h - 50, 196, 34)
        cards = max(3, min(6, (w - 228 - 120 + 8) // self.card_step))
        self.scroll.setFixedWidth(cards * self.card_step - 8)  # только целые карточки
        self.dock.adjustSize()
        self.dock.move(max(228, (w - self.dock.width()) // 2), h - self.dock.height() - 16)
        self.canvas.bottom = self.dock.height() + 30
        zones = self.hud_rects()
        if self.canvas.size() != self.last_size:
            self.last_size, self.zones = self.canvas.size(), zones
            self.canvas.keep_inside()
        elif zones != self.zones:  # список макросов или док изменили размер
            self.zones = zones
            self.canvas.settle()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if getattr(self, "panel", None):
            self.panel.setGeometry(self.rect())

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.WindowStateChange and hasattr(self, "shell"):
            self.shell.sync()

    def read(self, name):
        return json.loads((MACROS / f"{name}.json").read_text("utf-8"))

    def write(self, name, graph):
        (MACROS / f"{name}.json").write_text(json.dumps(graph, ensure_ascii=False, indent=2), "utf-8")

    def save(self, merge=None):
        if self.name:
            self.write(self.name, self.canvas.dump())
            self.canvas.commit(merge)

    def history(self, redo=False):
        c = self.canvas
        if self.panel or self.recorder or c.drag or c.group or c.band or c.rpress or c.pan is not None:
            return
        if not (c.redo if redo else c.undo):
            return
        self.close_popup()  # попап держит ссылки на ноды, которые сейчас пересоздадутся
        c.travel(redo)
        self.show_target()
        self.write(self.name, c.dump())
        self.bind_hotkeys()

    def switch_settings(self, panel, node):
        if self.popup is not panel:
            return
        at = panel.pos()
        self.open_settings(node, at - QPoint(12, 0))
        self.popup.move(max(8, min(at.x(), self.canvas.width() - self.popup.width() - 8)),
                        max(TOP + 8, min(at.y(), self.canvas.height() - self.popup.height() - 8)))

    def shortcut(self, obj, e):
        """Ctrl+Z / Ctrl+Y, Ctrl+A, Delete / Backspace и стрелки по типам. В полях ввода клавиши остаются полю."""
        if not isinstance(obj, QWidget) or obj.window() is not self:
            return False
        focus = QApplication.focusWidget()
        if isinstance(focus, (QLineEdit, QAbstractSpinBox, QPlainTextEdit, QTextEdit)) \
                or isinstance(focus, QComboBox) and focus.isEditable():
            return False
        mods, key, vk = e.modifiers(), e.key(), e.nativeVirtualKey()
        undo = key == Qt.Key_Z or vk == 0x5A  # виртуальные коды: русская раскладка
        redo = key == Qt.Key_Y or vk == 0x59
        if mods & Qt.ControlModifier and not mods & Qt.AltModifier and (undo or redo):
            self.history(redo or bool(mods & Qt.ShiftModifier))
            return True
        select = mods & Qt.ControlModifier and not mods & Qt.AltModifier and (key == Qt.Key_A or vk == 0x41)
        delete = key in (Qt.Key_Delete, Qt.Key_Backspace) and not mods & Qt.ControlModifier and not mods & Qt.AltModifier
        if (select or delete) and not (self.panel or self.recorder):
            if self.canvas.idle and not e.isAutoRepeat():
                self.select_all() if select else self.delete_selected()
            return True
        if key in (Qt.Key_Left, Qt.Key_Right) and isinstance(self.popup, NodeSettings) and len(self.popup.groups) > 1 \
                and not isinstance(focus, QComboBox):
            self.popup.cycle(-1 if key == Qt.Key_Left else 1)
            return True
        return False

    def select_all(self):
        self.close_popup()  # попап настраивал прежнее выделение
        self.canvas.select_all()

    def delete_selected(self):
        if not self.canvas.scene().selectedItems():
            return
        self.close_popup()
        self.canvas.remove_selected()
        self.bind_hotkeys()  # удалённые триггеры больше не слушаются

    def load(self, name):
        self.close_popup()
        self.name = name
        self.canvas.load(self.read(name))
        self.show_target()
        self.canvas.reset_history()
        self.refresh()
        self.bind_hotkeys()

    def refresh(self):
        while self.list_layout.count():
            w = self.list_layout.takeAt(0).widget()
            w.hide(); w.deleteLater()
        for f in sorted(MACROS.glob("*.json")):
            name = f.stem
            if self.search.text().lower() not in name.lower():
                continue
            dot = "#3fbf6f" if self.engine.running() and self.engine.name == name else "#6b7080"
            b = button(name, lambda n=name: self.load(n))
            b.setIcon(icon("dot", dot, dot))
            b.setCheckable(True); b.setChecked(name == self.name)
            b.setStyleSheet("text-align:left;padding:10px 62px 10px 10px")
            b.setFixedHeight(38)
            b.ensurePolished()
            b.setText(b.fontMetrics().elidedText(name, Qt.ElideRight, 100).replace("&", "&&"))
            tip(b, name, "u:Macro")
            row = QHBoxLayout(b)
            row.setContentsMargins(0, 0, 6, 0); row.setSpacing(2)
            row.addStretch()
            for ico, hover, key, slot in (("pencil", "#ffffff", "Rename macro", self.rename_macro), ("trash", "#F87171", "Delete macro", self.delete_macro)):
                small = RowIcon(ico, hover, lambda s=slot, n=name: s(n), b)
                tip(small, key, "u:" + key)
                row.addWidget(small)
            b.setContextMenuPolicy(Qt.CustomContextMenu)
            b.customContextMenuRequested.connect(lambda _, n=name: self.macro_menu(n))
            self.list_layout.addWidget(b)
        QTimer.singleShot(0, self.place)

    def name_dialog(self, title, value, done, ok_text="OK"):
        def ok(text):
            name = re.sub(r'[\\/:*?"<>|]', "", text).strip()
            if value and name == value:  # имя не менялось: просто закрыть
                return True
            if not name or (name.lower() != value.lower() and (MACROS / f"{name}.json").exists()):
                return False
            QTimer.singleShot(0, lambda: done(name))
        Dialog(self, title, value=value, on_ok=ok, ok_text=ok_text)

    def new_macro(self):
        def done(name, kind, key):
            try:
                self.write(name, templates.build(kind, TEMPLATES, IMAGES, key))
            except (OSError, ValueError) as e:
                return Dialog(self, T("Error"), str(e))
            self.search.clear()
            self.load(name)
        NewMacroDialog(self, MACROS, done)

    def show_popup(self, popup, pos):
        self.close_popup()
        self.popup = popup
        popup.setAttribute(Qt.WA_NoMousePropagation)
        if popup.width() > 400 or isinstance(popup, MacroMenu):
            popup.resize(popup.sizeHint())
        popup.move(max(8, min(pos.x(), self.canvas.width() - popup.width() - 8)), max(TOP + 8, min(pos.y(), self.canvas.height() - popup.height() - 8)))
        popup.show()
        popup.raise_()

    def quick_add(self, node, side, pos):
        self.show_popup(QuickAdd(self, node, side, self.canvas.mapToScene(pos)), pos)

    def macro_menu(self, name):
        self.show_popup(MacroMenu(self, name), self.canvas.mapFromGlobal(QCursor.pos()))

    def rename_macro(self, name):
        def done(new):
            (MACROS / f"{name}.json").rename(MACROS / f"{new}.json")
            self.load(new if self.name == name else self.name)
        self.name_dialog(T("Rename macro"), name, done, T("Save"))

    def delete_macro(self, name):
        def ok(_):
            (MACROS / f"{name}.json").unlink()
            left = sorted(f.stem for f in MACROS.glob("*.json"))
            if not left:
                self.write("New", {"nodes": [], "links": []})
                left = ["New"]
            self.name, current = None, self.name
            self.load(current if current in left else left[0])
        Dialog(self, T("Delete macro"), T("Delete macro '{}'?").format(name), on_ok=ok, ok_text=T("Delete"), danger=True)

    def unbind_hotkeys(self):
        if getattr(self, "bound", False):
            try:
                keyboard.unhook_all_hotkeys()
            except (AttributeError, KeyError, ValueError):
                pass
        self.bound, self.mouse_keys = False, {}
        if getattr(self, "mouse_timer", None):
            self.mouse_timer.stop()

    def recording(self, on):
        self.capturing = on
        if on:
            self.unbind_hotkeys()
        else:  # с задержкой, чтобы только что нажатая клавиша не запустила макрос
            QTimer.singleShot(300, self.bind_hotkeys)

    def bind_hotkeys(self):
        if getattr(self, "capturing", False):
            return
        self.unbind_hotkeys()
        keys = {}
        record = clean(self.cfg.get("record"))
        for f in ([] if self.recorder else MACROS.glob("*.json")):
            for n in self.read(f.stem)["nodes"]:
                if n["type"] == "Trigger":
                    key = clean(n["params"].get("hotkey", "F6"))
                    if key:
                        keys.setdefault(key, (f.stem, n["id"]))
        if clean(self.cfg.get("stop")) and not self.recorder:
            keys[clean(self.cfg["stop"])] = None
        if record:
            keys[record] = "record"
        for key, name in keys.items():
            if has_mouse(key):
                self.mouse_keys[key] = [name, is_pressed(key)]
                continue
            try:
                keyboard.add_hotkey(key, lambda n=name: self.hotkey.emit(n))
                self.bound = True
            except (ValueError, KeyError):
                self.set_status(f"Unknown hotkey: {key}")
        if self.mouse_keys:
            if not getattr(self, "mouse_timer", None):
                self.mouse_timer = QTimer(self, interval=15, timeout=self.poll_mouse)
            self.mouse_timer.start()

    def poll_mouse(self):
        for key, state in list(self.mouse_keys.items()):
            down = is_pressed(key)
            if down and not state[1]:
                self.hotkey.emit(state[0])
            state[1] = down

    def on_hotkey(self, target):
        if target is None:
            return self.engine.stop()
        now = time.monotonic()
        repeat, self.last_hot = now - self.last_hot < 0.6, now
        if repeat:  # автоповтор удерживаемой клавиши
            return
        if target == "record":
            return self.toggle_record()
        if not self.engine.running():
            self.run(*target)
        elif self.engine.mode != "Hold":
            self.engine.stop()

    def toggle_record(self):
        record.stop(self, MACROS) if self.recorder else record.start(self)

    def stop_macro(self):
        self.engine.stop()
        self.canvas.highlight("", True)

    def on_active(self, nid):
        stopped = self.engine.stop_event.is_set()
        show = self.cfg["highlight"] and not stopped and self.engine.name == self.name
        self.canvas.highlight(nid if show else "", stopped)

    def target_menu(self):
        self.close_popup()
        self.popup = target.TargetMenu(self)
        self.popup.setAttribute(Qt.WA_NoMousePropagation)
        x = self.target_btn.mapTo(self.shell, QPoint(0, 0)).x()
        self.popup.move(max(8, min(x, self.canvas.width() - self.popup.width() - 8)), TOP + 4)
        self.popup.show()

    def show_target(self):
        target.label(self.target_btn, self.canvas.target)

    def run(self, name=None, only=None):
        name = name or self.name
        self.engine.start(name, self.read(name), self.cfg["tick"], only)

    def set_status(self, text):
        self.status_text = text
        self.show_status()
        QTimer.singleShot(50, self.refresh)

    def show_status(self):
        """Переводится только служебное начало строки: имя макроса и текст ошибки остаются как есть."""
        head, sep, tail = self.status_text.partition(" • ")
        if not sep:
            head, sep, tail = self.status_text.partition(": ")
        self.state.setText(f"{T('Status')}: {T(head)}{sep}{tail}")

    def open_settings(self, node, pos):
        self.close_popup()
        self.popup = (LoopSettings if isinstance(node, Link) else NodeSettings)(self, node)
        self.popup.setAttribute(Qt.WA_NoMousePropagation)
        self.popup.ensurePolished()
        self.popup.resize(self.popup.sizeHint())
        w, h = self.popup.width(), self.popup.height()
        x = pos.x() + 12 if pos.x() + 20 + w <= self.canvas.width() else pos.x() - w - 12
        self.popup.move(max(8, min(x, self.canvas.width() - w - 8)), max(TOP + 8, min(pos.y(), self.canvas.height() - h - 8)))
        self.popup.show()

    def close_popup(self):
        popup, self.popup = self.popup, None
        if popup:
            popup.hide()
            popup.deleteLater()

    def drop_orphan(self):
        if isinstance(self.popup, LoopSettings) and self.popup.link.scene() is None:
            self.close_popup()
        if self.popup and self.popup.node and any(n.data_["id"] not in self.canvas.nodes
                                                  for n in getattr(self.popup, "targets", [self.popup.node])):
            self.close_popup()

    def eventFilter(self, obj, e):
        if e.type() == QEvent.KeyPress and self.shortcut(obj, e):
            return True
        if obj is self.canvas and e.type() == QEvent.Resize:
            QTimer.singleShot(0, self.place)
        if e.type() == QEvent.Wheel and isinstance(obj, QWidget) and (obj is self.dock or self.dock.isAncestorOf(obj)):
            self.slide(-e.angleDelta().y() * 2)
            return True
        if self.popup and isinstance(obj, QWidget) and obj.window() is self:
            if e.type() == QEvent.MouseButtonPress:
                if not self.popup.rect().contains(self.popup.mapFromGlobal(e.globalPosition().toPoint())):
                    self.close_popup()
            elif e.type() == QEvent.KeyPress and e.key() == Qt.Key_Escape:
                self.close_popup()
                return True
        return False

    def options(self):
        self.close_popup()
        self.panel = SettingsOverlay(self)

    def set_cfg(self, key, value):
        if key == "lang":
            value = i18n.set_language(value)
        self.cfg[key] = value
        try:
            CONFIG.write_text(json.dumps(self.cfg), "utf-8")
        except OSError:  # настройка всё равно применяется на этот запуск
            self.set_status("Could not save settings")
        if key == "autostart":
            self.autostart(value)
        elif key in ("stop", "record"):
            self.bind_hotkeys()
        elif key in ("grid", "step"):
            setattr(self.canvas, key, value)
            self.canvas.viewport().update()
        elif key == "lang":
            self.retranslate_ui()
            if isinstance(self.panel, SettingsOverlay):  # пересобрать окно настроек на новом языке
                self.panel.close_panel()
                self.options()

    def retranslate_ui(self):
        """Обновляет все уже созданные тексты; окна и тултипы берут T() при открытии."""
        app = QApplication.instance()
        app.removeTranslator(self.qt_translator)  # стандартные меню полей ввода (Копировать, Вставить)
        if i18n.LANG == "ru" and self.qt_translator.load("qtbase_ru", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
            app.installTranslator(self.qt_translator)
        tips.hide()
        self.close_popup()  # настройки ноды, группы, цикла и быстрые меню соберутся заново при открытии
        self.canvas.grid, self.canvas.step = self.cfg["grid"], self.cfg["step"]
        self.search.setPlaceholderText(T("Search macros..."))
        for b, text in ((self.new_btn, "New Macro"), (self.run_btn, "Run"), (self.stop_btn, "Stop"), (self.rec_btn, "Record")):
            b.setText(T(text))
        self.show_status()
        self.show_target()
        for b, name in zip(self.cat_buttons, self.cats):
            b.setText(T(name))
        for kind, b in self.spawners.items():
            words = T(NAMES.get(kind, kind)).split(" ")
            b.setText(" ".join(words[:(len(words) + 1) // 2]) + ("\n" + " ".join(words[(len(words) + 1) // 2:]) if len(words) > 1 else ""))
        width = 118
        for b in self.spawners.values():
            b.ensurePolished()
            width = max(width, *[b.fontMetrics().horizontalAdvance(line) + 18 for line in b.text().split("\n")])
        for b in self.spawners.values():
            b.setFixedWidth(width)
        self.card_step = width + self.icons.spacing()
        self.scroll.horizontalScrollBar().setValue(0)
        if self.canvas.capsule:
            self.canvas.capsule.retranslate()
            self.canvas.place_capsule()
        if self.recorder:
            self.rec_widget.retranslate()
        self.canvas.scene().update()  # подписи на уже созданных нодах
        self.canvas.viewport().update()
        self.place()

    def autostart(self, on):
        import winreg
        cmd = f'"{sys.executable}"' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{Path(sys.argv[0]).resolve()}"'
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, "MacroFlow", 0, winreg.REG_SZ, cmd)
            else:
                try: winreg.DeleteValue(k, "MacroFlow")
                except FileNotFoundError: pass

    def export(self):
        def done(path):
            try:
                shutil.copy(MACROS / f"{self.name}.json", path)
            except OSError as e:
                Dialog(self, T("Export macro"), f"{T('Could not save the file')}: {e}")
        docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        FileDialog(self, T("Export macro"), docs, (".json",), done, save=f"{self.name}.json")

    def import_(self):
        docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        FileDialog(self, T("Import macro"), docs, (".json",), self.import_file)

    def import_file(self, path):
        name = Path(path).stem
        if (MACROS / f"{name}.json").exists():
            name += f"_{int(time.time())}"
        try:
            data = json.loads(Path(path).read_text("utf-8"))
            assert all(n["type"] in TYPES for n in data["nodes"]) and "links" in data
        except Exception:
            Dialog(self, T("Import macro"), T("Not a macro file"))
            return
        commands = [n["params"].get("command", n["params"].get("name", "")) for n in data["nodes"] if n["type"] in ("Launch App", "Close / Kill")]
        commands += [f"{n['params'].get('method', 'GET')} {n['params'].get('url', '')} {n['params'].get('body', '')}" for n in data["nodes"] if n["type"] == "HTTP Request"]
        def finish(_=""):
            self.write(name, data)
            self.load(name)
        if commands:
            Dialog(self, T("Import macro"), T("This macro runs commands or sends web requests. Import?") + "\n" + "\n".join(commands), on_ok=finish)
        else:
            finish()

    def closeEvent(self, e):
        self.engine.stop()
        self.save()
        super().closeEvent(e)
