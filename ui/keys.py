"""Кнопка записи бинда: клик, затем клавиша, комбинация или Mouse4/Mouse5."""
from PySide6.QtCore import Qt, QEvent, QTimer
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QApplication
from core.hotkeys import clean, parts
from ui.cursor import cur
from ui.i18n import T

MODS = {Qt.Key_Control: "ctrl", Qt.Key_Alt: "alt", Qt.Key_Shift: "shift", Qt.Key_Meta: "windows", Qt.Key_AltGr: "alt gr"}
NAMES = {Qt.Key_Space: "space", Qt.Key_Return: "enter", Qt.Key_Enter: "enter", Qt.Key_Tab: "tab", Qt.Key_Backtab: "tab",
         Qt.Key_Backspace: "backspace", Qt.Key_Delete: "delete", Qt.Key_Insert: "insert", Qt.Key_Home: "home", Qt.Key_End: "end",
         Qt.Key_PageUp: "page up", Qt.Key_PageDown: "page down", Qt.Key_Left: "left", Qt.Key_Right: "right", Qt.Key_Up: "up",
         Qt.Key_Down: "down", Qt.Key_CapsLock: "caps lock", Qt.Key_Print: "print screen", Qt.Key_ScrollLock: "scroll lock",
         Qt.Key_Pause: "pause", Qt.Key_NumLock: "num lock", Qt.Key_Menu: "menu"}
# физические клавиши Windows, чтобы русская раскладка не мешала
OEM = dict(zip((0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0, 0xDB, 0xDC, 0xDD, 0xDE), ";=,-./`[\\]'"))

def key_name(e):
    key, vk = e.key(), e.nativeVirtualKey()
    if key in NAMES:
        return NAMES[key]
    if Qt.Key_F1 <= key <= Qt.Key_F24:
        return f"f{int(key) - int(Qt.Key_F1) + 1}"
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        return chr(vk).lower()
    if vk in OEM:
        return OEM[vk]
    return e.text().strip().lower()

def pretty(value):
    return " + ".join(p.title() for p in parts(value)) or T("Not set")

class HotkeyRecorderButton(QWidget):
    def __init__(self, value, changed):
        super().__init__()
        self.value, self.changed, self.recording, self.lone = clean(value), changed, False, []
        row = QHBoxLayout(self); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(4)
        self.main, self.reset = QPushButton(), QPushButton("×")
        self.reset.setFixedWidth(30)
        for b in (self.main, self.reset):
            b.setCursor(cur("hand")); b.setFocusPolicy(Qt.NoFocus)
        row.addWidget(self.main, 1); row.addWidget(self.reset)
        self.main.clicked.connect(self.start)
        self.reset.clicked.connect(self.clear)
        self.pulse = QTimer(self, interval=450, timeout=self.blink)
        self.show_value()

    def show_value(self):
        self.main.setStyleSheet("")
        self.main.setText(pretty(self.value).replace("&", "&&"))
        self.reset.setEnabled(bool(self.value))

    def blink(self):
        self.bright = not self.bright
        color = "#00E5FF" if self.bright else "#5b8f99"
        self.main.setStyleSheet(f"border:1px solid #00E5FF;color:{color}")

    def notify_window(self, on):
        hook = getattr(self.window(), "recording", None)
        if hook:
            hook(on)

    def start(self):
        if self.recording:
            return
        self.recording, self.lone, self.bright = True, [], False
        self.notify_window(True)  # глобальные хоткеи молчат, пока идёт запись
        self.main.setText(T("Press any key..."))
        self.blink(); self.pulse.start()
        self.setFocusPolicy(Qt.StrongFocus); self.setFocus()
        QApplication.instance().installEventFilter(self)

    def stop(self):
        if not self.recording:
            return
        self.recording = False
        self.pulse.stop()
        QApplication.instance().removeEventFilter(self)
        self.show_value()
        self.notify_window(False)

    def commit(self, names):
        self.value = "+".join(dict.fromkeys(names))
        self.stop()
        self.changed(self.value)

    def clear(self):
        self.stop()
        self.value = ""
        self.show_value()
        self.changed("")
        self.notify_window(False)

    def mods(self, e):
        flags = e.modifiers()
        return [n for f, n in ((Qt.ControlModifier, "ctrl"), (Qt.AltModifier, "alt"), (Qt.ShiftModifier, "shift"), (Qt.MetaModifier, "windows")) if flags & f]

    def eventFilter(self, obj, e):
        t = e.type()
        if t == QEvent.ShortcutOverride:
            e.accept()
            return True
        if t == QEvent.KeyPress:
            if e.isAutoRepeat():
                return True
            if e.key() == Qt.Key_Escape:
                self.stop()
            elif e.key() in MODS:
                self.lone.append(MODS[e.key()])
            else:
                name = key_name(e)
                if name:
                    self.commit(self.mods(e) + [name])
            return True
        if t == QEvent.KeyRelease:
            if e.key() in MODS and self.lone:  # одиночный модификатор (Shift, Ctrl…)
                self.commit(self.lone)
            return True
        if t == QEvent.MouseButtonPress:
            side = {Qt.XButton1: "mouse4", Qt.XButton2: "mouse5"}.get(e.button())
            if side:
                self.commit(self.mods(e) + [side])
                return True
            self.stop()
        if t == QEvent.WindowDeactivate and obj is self.window():
            self.stop()
        return False

    def hideEvent(self, e):
        self.stop()
        super().hideEvent(e)
