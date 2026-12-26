"""Запись мыши и клавиатуры в список шагов [тип ноды, параметры]. pynput слушает в своих daemon-потоках, события разбираются в главном потоке Qt через Signal."""
import time
from PySide6.QtCore import QCoreApplication, QEvent, QObject, Qt, Signal, Slot

MODS = ("ctrl", "alt", "shift", "windows", "alt gr")
RENAME = {"cmd": "windows", "ctrl_l": "ctrl", "ctrl_r": "ctrl", "alt_l": "alt", "alt_r": "alt", "alt_gr": "alt gr",
          "shift_r": "shift", "shift_l": "shift", "cmd_r": "windows", "cmd_l": "windows"}
OEM = dict(zip((0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0, 0xDB, 0xDC, 0xDD, 0xDE), ";=,-./`[\\]'"))
ms = lambda sec, low=10: max(low, int(round(sec * 100)) * 10)  # округление до 10 мс

class Recorder(QObject):
    raw = Signal(str, tuple, float)  # из потоков слушателей: метод, аргументы, время
    changed = Signal()               # буфер обновился (главный поток)

    def __init__(self, stop_key="f9", ignore=lambda x, y: False):
        super().__init__()
        self.raw.connect(self.apply, Qt.QueuedConnection)
        self.stop_keys = {p.strip() for p in stop_key.lower().split("+") if p.strip() and p.strip() not in MODS}
        self.ignore = ignore
        self.steps, self.last, self.pos = [], None, None
        self.buttons, self.keys, self.mods, self.text = {}, {}, {}, None
        self.listeners = []

    def add(self, kind, params, start, end=None):
        if self.last is not None and start - self.last > 0.05:
            d = ms(start - self.last)
            self.steps.append(["Delay", {"min": d, "max": d}])
        self.steps.append([kind, params])
        self.last, self.text = end or start, None
        return params

    def click(self, x, y, button, pressed, t):
        side = {"x1": "mouse4", "x2": "mouse5"}.get(button)
        if side in self.stop_keys:
            return
        if pressed:
            if not self.ignore(x, y):
                for name, mod in self.mods.items():  # Shift+клик: модификатор должен быть зажат
                    mod["used"] = True
                    if not mod["down"]:
                        mod["down"] = True
                        self.add("Key Press", {"key": name, "action": "Key Down"}, t)
                self.buttons[button] = (x, y, t)
            return
        if button not in self.buttons:
            return
        x0, y0, t0 = self.buttons.pop(button)
        b = button.title() if len(button) > 2 else button.upper()
        if max(abs(x - x0), abs(y - y0)) > 15:
            self.add("Mouse Drag", {"button": b, "x": x0, "y": y0, "x2": x, "y2": y, "duration": min(ms(t - t0, 100), 5000)}, t0, t)
        else:
            held = t - t0 >= 0.4
            self.add("Mouse Click", {"button": b, "x": x0, "y": y0, "offset": 0, "action": "Hold" if held else "Single",
                                     "hold": ms(t - t0)}, t0, t)
        self.pos = (x, y)

    def scroll(self, x, y, dy, t):
        if not dy or self.ignore(x, y):
            return
        way, ticks = "Up" if dy > 0 else "Down", max(1, round(abs(dy)))
        prev = self.steps[-1] if self.steps else None
        if prev and prev[0] == "Mouse Scroll" and prev[1]["direction"] == way and t - self.last < 0.3:
            prev[1]["ticks"] += ticks
            self.last = t
            return
        if not self.pos or max(abs(x - self.pos[0]), abs(y - self.pos[1])) > 15:
            self.add("Mouse Move", {"x": x, "y": y, "offset": 0}, t)
            self.pos = (x, y)
        self.add("Mouse Scroll", {"direction": way, "ticks": ticks}, t)

    def key(self, name, char, pressed, t):
        if not name or name in self.stop_keys:
            return
        if name in MODS:
            if pressed:
                self.mods.setdefault(name, {"t": t, "used": False, "down": False})
                return
            mod = self.mods.pop(name, None)
            if mod and mod["down"]:
                self.add("Key Press", {"key": name, "action": "Key Up"}, t)
            elif mod and not mod["used"]:
                d = ms(t - mod["t"], 20)
                self.add("Key Press", {"key": name, "min": d, "max": d}, mod["t"], t)
            return
        if not pressed:
            item = self.keys.pop(name, None)
            if item:
                params, t0 = item
                if params is not None and t - t0 >= 0.2:  # удержание (например, W в игре)
                    params["min"] = params["max"] = ms(t - t0)
                if self.steps and self.steps[-1][1] is params:
                    self.last = t
            return
        if name in self.keys:  # автоповтор
            return
        for mod in self.mods.values():
            mod["used"] = True
        combo = [m for m in self.mods if m in ("ctrl", "alt", "windows")]
        printable = bool(char) and char.isprintable() and (not combo or "alt gr" in self.mods)
        if printable:
            prev = self.steps[-1] if self.steps else None
            if self.text and t - self.text["t"] < 0.3 and prev:
                if prev[0] == "Key Press":  # второй быстрый символ: превращаем в Type Text
                    prev[0], prev[1] = "Type Text", {"text": self.text["first"]}
                prev[1]["text"] += char
                gap = min(max(ms(t - self.text["t"]), 10), 300)
                prev[1]["min"] = prev[1]["max"] = gap
                self.text["t"] = self.last = t
                self.keys[name] = (None, t)
                return
        if combo and not any(m["down"] for m in self.mods.values()):
            self.add("Key Combo", {"combo": "+".join([*self.mods, name])}, t)
            params = None
        else:
            params = self.add("Key Press", {"key": name, "min": 40, "max": 90}, t)
        self.keys[name] = (params, t)
        if printable and name != "space":
            self.text = {"t": t, "first": char}

    def start(self):
        from pynput import keyboard, mouse

        def name_of(key):
            if isinstance(key, keyboard.Key):
                return RENAME.get(key.name, key.name.replace("_", " ")), " " if key.name == "space" else None
            vk, char = key.vk or 0, key.char
            if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
                return chr(vk).lower(), char
            if 0x60 <= vk <= 0x69:
                return str(vk - 0x60), char
            return OEM.get(vk, (char or "").lower()), char

        # Сигнатуры без *args: pynput 1.8+ передаёт ещё и injected, и лишний аргумент ронял каждое событие.
        def on_click(x, y, button, pressed, injected=False):
            self.raw.emit("click", (x, y, button.name, pressed), time.monotonic())

        def on_scroll(x, y, dx, dy, injected=False):
            self.raw.emit("scroll", (x, y, dy), time.monotonic())

        def on_press(key, injected=False):
            self.raw.emit("key", (*name_of(key), True), time.monotonic())

        def on_release(key, injected=False):
            self.raw.emit("key", (*name_of(key), False), time.monotonic())

        self.listeners = [mouse.Listener(on_click=on_click, on_scroll=on_scroll),
                          keyboard.Listener(on_press=on_press, on_release=on_release)]
        for listener in self.listeners:
            listener.start()

    @Slot(str, tuple, float)
    def apply(self, method, args, t):
        getattr(self, method)(*args, t)
        self.changed.emit()

    def stop(self):
        for listener in self.listeners:
            listener.stop()
        for listener in self.listeners:
            listener.join(1.0)
        QCoreApplication.sendPostedEvents(self, QEvent.MetaCall.value)  # дочитать очередь до сборки графа
        for name, mod in self.mods.items():
            if mod["down"]:
                self.steps.append(["Key Press", {"key": name, "action": "Key Up"}])
        self.mods = {}
        return self.steps

def graph(steps, hotkey, loop):
    """Цепочка змейкой по 5 нод в ряд, соединённая по порядку."""
    items = [["Trigger", {"hotkey": hotkey}], *steps]
    nodes, links = [], []
    for i, (kind, params) in enumerate(items):
        row, col = divmod(i, 5)
        nodes.append({"id": "start" if not i else f"r{i}", "type": kind, "params": params,
                      "x": (4 - col if row % 2 else col) * 280, "y": row * 180})
        if i:
            sides = ("B", "T") if not col else ("L", "R") if row % 2 else ("R", "L")
            links.append([nodes[i - 1]["id"], "out", nodes[i]["id"], *sides])
    if loop and steps:
        links.append([nodes[-1]["id"], "out", "start", "B", "B" if len(items) <= 5 else "L",
                      {"mode": "inf", "count": 3, "delay": 50}])
    return {"nodes": nodes, "links": links}
