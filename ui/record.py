"""Мини-виджет REC поверх всех окон и управление записью."""
import ctypes, re
from ctypes import wintypes
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QWidget, QFrame, QHBoxLayout, QVBoxLayout, QLabel, QApplication
from core.recorder import Recorder, graph
from core import window
from core.hotkeys import clean
from ui.i18n import T
from ui.modal import Dialog

class RecWidget(QWidget):
    def __init__(self, win):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        from ui.overlays import button
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        card = QFrame(objectName="rec")
        card.setStyleSheet("#rec{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba(78,88,108,135),stop:0.4 rgba(24,28,36,110));"
                           "border:1px solid rgba(255,255,255,35);border-radius:14px}")
        QVBoxLayout(self).addWidget(card)
        row = QHBoxLayout(card); row.setContentsMargins(14, 8, 8, 8); row.setSpacing(14)
        self.dot, self.count = QLabel(), QLabel()
        self.stop_btn = button("", win.toggle_record, ico="stop")
        for w in (self.dot, self.count, self.stop_btn):
            row.addWidget(w)
        self.on = False
        self.timer = QTimer(self, interval=450, timeout=self.tick)
        self.timer.start(); self.win = win
        win.recorder.changed.connect(self.refresh)
        self.retranslate()
        self.tick()
        self.adjustSize()
        area = QApplication.primaryScreen().availableGeometry()
        self.move(area.center().x() - self.width() // 2, area.top() + 8)

    def retranslate(self):
        key = clean(self.win.cfg.get("record"))
        self.dot.setText("● " + T("REC"))
        self.stop_btn.setText(T("Stop") + (f" ({key.upper()})" if key else ""))
        self.refresh()

    def tick(self):
        self.on = not self.on
        self.dot.setStyleSheet(f"font-weight:600;color:{'#EF4444' if self.on else '#7f2d2d'}")
        self.refresh()

    def refresh(self):
        steps = self.win.recorder.steps if self.win.recorder else []
        self.count.setText(f"{T('Events')}: {sum(s[0] != 'Delay' for s in steps)}")

def start(win):
    win.engine.stop()
    win.close_popup()
    if win.panel:
        win.panel.close_panel()
    def ignore(x, y):  # только мини-виджет, в физических пикселях (как координаты pynput)
        rect = wintypes.RECT()  # каждый раз заново: ширина растёт вместе со счётчиком
        ctypes.windll.user32.GetWindowRect(int(win.rec_widget.winId()), ctypes.byref(rect))
        return rect.left <= x < rect.right and rect.top <= y < rect.bottom
    recorder = Recorder(clean(win.cfg.get("record")), ignore)
    try:
        recorder.start()
    except ImportError:
        return Dialog(win, T("Record"), "pip install pynput")
    win.recorder = recorder
    win.rec_widget = RecWidget(win)
    win.rec_widget.show()
    win.rec_full = win.isMaximized(), win.isFullScreen()
    win.hide()
    win.bind_hotkeys()  # во время записи активна только клавиша записи

def stop(win, macros):
    steps = win.recorder.stop()
    win.recorder = None
    win.rec_widget.close(); win.rec_widget.deleteLater()
    maximized, full = win.rec_full
    win.showFullScreen() if full else win.showMaximized() if maximized else win.showNormal()
    win.activateWindow()
    if not steps:
        return win.bind_hotkeys()
    win.unbind_hotkeys()  # пока вводится имя, F9 и бинды макросов не срабатывают
    QTimer.singleShot(50, lambda: ask_name(win, macros, steps))  # после разворота окна

class SaveDialog(Dialog):
    def mousePressEvent(self, e):
        pass  # клик мимо окна не должен терять запись

    def close_panel(self):
        super().close_panel()
        QTimer.singleShot(300, self.win.bind_hotkeys)

def ask_name(win, macros, steps):
    number = 1
    while (macros / f"Recorded Macro {number}.json").exists():
        number += 1

    def ok(text):
        name = re.sub(r'[\\/:*?"<>|]', "", text).strip()
        if not name or (macros / f"{name}.json").exists():
            return False
        QTimer.singleShot(0, lambda: save(win, macros, name, steps))

    win.activateWindow()
    ctypes.windll.user32.SetForegroundWindow(int(win.winId()))
    SaveDialog(win, T("Save Recorded Macro"), value=f"Recorded Macro {number}", on_ok=ok,
               ok_text=T("Save"), cancel_text="Discard")

def save(win, macros, name, steps):
    used = {clean(n["params"].get("hotkey", "F6")) for f in macros.glob("*.json")
            for n in win.read(f.stem)["nodes"] if n["type"] == "Trigger"}
    data = graph(steps, "" if "f6" in used else "F6", win.cfg["autoloop"])
    bound = win.canvas.target
    at = window.origin(bound) if bound else None
    if at:  # запись наследует цель открытого макроса
        for n in data["nodes"]:
            n["params"] = window.shift(n["params"], -at[0], -at[1])
        data["target_window"] = bound
    win.write(name, data)
    win.search.clear()
    win.load(name)
