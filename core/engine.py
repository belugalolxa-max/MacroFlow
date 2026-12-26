import ctypes, math, os, random, subprocess, threading, time, winsound
import urllib.parse, urllib.request
from ctypes import wintypes as wt
import keyboard
from PySide6.QtCore import QObject, Signal
from core import vision
from core import window as binding

u32 = ctypes.windll.user32
PTR = ctypes.c_size_t

from core.hotkeys import MOUSE, clean, parts, is_pressed

class MI(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("data", wt.DWORD), ("flags", wt.DWORD), ("time", wt.DWORD), ("extra", PTR)]
class KI(ctypes.Structure):
    _fields_ = [("vk", wt.WORD), ("scan", wt.WORD), ("flags", wt.DWORD), ("time", wt.DWORD), ("extra", PTR)]
class U(ctypes.Union):
    _fields_ = [("mi", MI), ("ki", KI)]
class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", U)]

BUTTONS = {"Left": (2, 4, 0), "Right": (8, 16, 0), "Middle": (32, 64, 0), "X1": (128, 256, 1), "X2": (128, 256, 2)}
EXTENDED = {"up", "down", "left", "right", "insert", "delete", "home", "end", "page up", "page down", "right ctrl", "right alt", "windows"}

def send(kind, **kw):
    u = U(mi=MI(**kw)) if kind == 0 else U(ki=KI(**kw))
    u32.SendInput(1, ctypes.byref(INPUT(kind, u)), ctypes.sizeof(INPUT))

def send_key(name, up=False):
    name = clean(name)
    if not name:
        return
    if name in MOUSE:
        data, flag = MOUSE[name][1], 256 if up else 128
        send(0, **{MI._fields_[2][0]: data, MI._fields_[3][0]: flag})
        return
    try:
        scan = keyboard.key_to_scan_codes(name)[0]
    except (ValueError, IndexError):
        return
    flags = 8 | (2 if up else 0) | (1 if name in EXTENDED else 0)
    send(1, scan=scan & 0xFF, flags=flags)

class Flow(Exception):
    pass

TRIGGERS = ("Color Area Trigger", "Trigger", "Pixel Trigger", "Window Trigger", "Image Trigger", "Timer Trigger", "Process Trigger", "Idle Trigger")

def windows(title):
    found = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def each(h, _):
        buf = ctypes.create_unicode_buffer(256)
        u32.GetWindowTextW(h, buf, 256)
        if u32.IsWindowVisible(h) and title and title.lower() in buf.value.lower():
            found.append(h)
        return True
    u32.EnumWindows(each, 0)
    return found

class ProcessEntry(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("usage", wt.DWORD), ("pid", wt.DWORD), ("heap", PTR), ("module", wt.DWORD), ("threads", wt.DWORD),
                ("parent", wt.DWORD), ("priority", wt.LONG), ("flags", wt.DWORD), ("exe", wt.WCHAR * 260)]

class LastInput(ctypes.Structure):
    _fields_ = [("size", wt.UINT), ("time", wt.DWORD)]

def process_running(name):
    name = name.strip().lower()
    if not name:
        return False
    if not name.endswith(".exe"):
        name += ".exe"
    k = ctypes.windll.kernel32
    k.CreateToolhelp32Snapshot.restype = wt.HANDLE
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [wt.HANDLE, ctypes.c_void_p]
    k.CloseHandle.argtypes = [wt.HANDLE]
    snap = k.CreateToolhelp32Snapshot(2, 0)
    if snap == wt.HANDLE(-1).value:
        raise OSError("cannot list processes")
    entry = ProcessEntry(size=ctypes.sizeof(ProcessEntry))
    try:
        more = k.Process32FirstW(snap, ctypes.byref(entry))
        while more:
            if entry.exe.lower() == name:
                return True
            more = k.Process32NextW(snap, ctypes.byref(entry))
        return False
    finally:
        k.CloseHandle(snap)

def idle_seconds():
    info = LastInput(size=ctypes.sizeof(LastInput))
    u32.GetLastInputInfo(ctypes.byref(info))
    tick = ctypes.windll.kernel32.GetTickCount() & 0xFFFFFFFF
    return ((tick - info.time) & 0xFFFFFFFF) / 1000

MEDIA = {"Play / Pause": 0xB3, "Next Track": 0xB0, "Previous Track": 0xB1, "Volume Up": 0xAF, "Volume Down": 0xAE, "Mute": 0xAD}

def blank(p):
    """Точку удалили на экране, а нода всё ещё должна брать координаты из настроек."""
    return bool(p.get("unset")) and p.get("target") != "Found image" and p.get("what") != "Image"

def pixel_ok(p):
    if blank(p):
        return False
    b, g, r = vision.grab((p["x"], p["y"], 1, 1))[0][0, 0]
    want = bytes.fromhex(p["color"].lstrip("#"))
    return max(abs(int(a) - w) for a, w in zip((r, g, b), want)) <= p["tolerance"]

class Engine(QObject):
    active = Signal(str)
    # нить цикла: (нода, выход) -> параметры
    threads = {}
    status = Signal(str)
    notify = Signal(str)

    def __init__(self):
        super().__init__()
        self.thread, self.stop_event, self.name, self.mode = None, threading.Event(), None, None

    def running(self):
        return bool(self.thread and self.thread.is_alive())

    def start(self, name, graph, tick, only=None):
        if self.running():
            return
        self.stop_event = threading.Event()
        self.target, self.hwnd = graph.get("target_window"), None
        self.name, self.tick, self.found, self.only = name, max(tick, 1) / 1000, None, only
        self.counts, self.held, self.buttons = {}, set(), set()
        self.vars, self.depth = {}, 0
        self.passed = {}
        self.nodes = {n["id"]: n for n in graph["nodes"]}
        self.links = {(a, port): b for a, port, b, *_ in graph["links"]}
        self.threads = self._threads(graph)
        self.mode = self.nodes[only]["params"].get("mode", "Press") if only else None
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @staticmethod
    def _threads(graph):
        return {(l[0], l[1]): l[5] for l in graph["links"] if len(l) > 5 and l[5]}

    def stop(self):
        self.stop_event.set()

    def wait(self, sec):
        if self.stop_event.wait(sec):
            return True
        self._guard()
        return self.stop_event.is_set()

    def _guard(self):
        """Пока целевое окно не активно, макрос стоит: всё зажатое отпускается."""
        if not self.hwnd or threading.current_thread() is not self.thread or binding.focused(self.hwnd):
            return
        keys = list(self.held)
        self.held.clear()
        for k in keys:
            send_key(k, up=True)
        for b in list(self.buttons):
            self._button(b, False)
        self.status.emit(f"Paused • {self.name}")
        while not binding.focused(self.hwnd) and not self.stop_event.wait(0.1):
            if not binding.alive(self.hwnd):
                self.stop()
        if not self.stop_event.wait(0.15):
            for k in keys:
                send_key(k)
                self.held.add(k)
            self.status.emit(f"Running • {self.name}")

    def _local(self, p):
        """Точки из JSON отсчитаны от клиентской области цели: переводим в экранные."""
        if not self.hwnd:
            return p
        x, y, w, h = binding.client(self.hwnd)
        q = binding.shift(p, x, y)
        if "region" in q and not q["region"]:  # «весь экран» означает всё окно
            q["region"] = [x, y, w, h]
        return q

    def pause(self, p):
        return self.wait(random.uniform(*sorted((p["min"], p["max"]))) / 1000)

    def _run(self):
        self.status.emit(f"Running • {self.name}")
        end = "Idle"
        try:
            if self.target:
                self.hwnd = binding.find(self.target)
                if not self.hwnd:
                    raise RuntimeError("target window not found")
                binding.focus(self.hwnd)
                self.stop_event.wait(0.2)
            ids = [self.only] if self.only else [i for i, n in self.nodes.items() if n["type"] in TRIGGERS]
            if not ids:
                end = "Add a trigger node"
            watch = [i for i in ids if self.nodes[i]["type"] != "Trigger"]
            for i in ids:
                while i not in watch and not self.stop_event.is_set():
                    self._chain(i, set())
                    if self.mode not in ("Hold", "Toggle") or self.wait(self.tick):
                        break
                    if self.mode == "Hold" and not is_pressed(self.nodes[i]["params"].get("hotkey")):
                        break
            last = {}
            while watch and not self.wait(max(self.tick, 0.05)):
                for i in watch:
                    n = self.nodes[i]
                    q, t = self._local(n["params"]), n["type"]
                    if t == "Timer Trigger":
                        sec = max(q["every"], 1) * (60 if q["unit"] == "Minutes" else 1)
                        if i not in last:
                            last[i] = time.monotonic() + sec
                        elif time.monotonic() >= last[i]:
                            self._chain(i, set())
                            last[i] = time.monotonic() + sec
                        continue
                    if t == "Color Area Trigger":
                        frame, old = vision.grab(q["region"])[0].astype("int16"), last.get(i)
                        last[i] = frame
                        if old is not None and (abs(frame - old).max(axis=2) > 25).mean() * 100 >= q["percent"]:
                            self._chain(i, set())
                            last[i] = None
                        continue
                    if t == "Idle Trigger":
                        idle = idle_seconds() >= max(q["seconds"], 1)
                        if idle and not last.get(i):
                            self._chain(i, set())
                        last[i] = idle
                        continue
                    if t == "Process Trigger":
                        checked, was = last.get(i, (0, None))
                        if time.monotonic() - checked >= 1:  # список процессов читаем раз в секунду
                            on = process_running(q["name"])
                            last[i] = (time.monotonic(), on)
                            if was is not None and on != was and on == (q["event"] == "Starts"):
                                self._chain(i, set())
                        continue
                    if t == "Pixel Trigger":
                        now = pixel_ok(q)
                    elif t == "Image Trigger":
                        now = bool(self._find(q))
                    else:
                        now = u32.GetForegroundWindow() in windows(q["title"])
                    if now and not last.get(i):
                        self._chain(i, set())
                    last[i] = now
        except Flow:
            pass
        except Exception as e:
            end = f"Error: {e}"
        finally:
            for k in list(self.held):
                send_key(k, up=True)
            for b in list(self.buttons):
                self._button(b, False)
        self.active.emit("")
        self.status.emit(end)

    def _chain(self, nid, loops):
        done = {}  # сколько раз пройдена каждая нить
        while nid in self.nodes and nid not in loops and not self.stop_event.is_set():
            node = self.nodes[nid]
            if not self.depth:
                self.active.emit(nid)
            self._guard()
            if self.stop_event.is_set():
                return
            p, kind, port = self._local(node["params"]), node["type"], "out"
            if blank(p):  # без точки нода ничего не делает и уходит по «неуспешной» ветке
                port = {"Pixel Color Check": "False", "Wait For": "False", "Wait Until Gone": "False", "While": "Done"}.get(kind, "out")
            elif kind == "Loop":
                i = 0
                while (p["count"] == 0 or i < p["count"]) and not self.wait(self.tick):
                    if self._body(nid, loops):
                        break
                    i += 1
                port = "Done"
            elif kind == "Delay":
                self.pause(p)
            elif kind == "Condition":
                n = self.counts[nid] = self.counts.get(nid, 0) + 1
                v = self.vars.get(p["var"], 0)
                v = v if isinstance(v, int) else 0
                ok = {"Count < N": n < p["n"], "Count >= N": n >= p["n"], "Every N-th": n % max(p["n"], 1) == 0, "Last search found": bool(self.found), "Var > N": v > p["n"], "Var < N": v < p["n"], "Var = N": v == p["n"]}[p["check"]]
                port = "True" if ok else "False"
            elif kind == "Random Branch":
                w = [p["a"], p["b"], p["c"]]
                port = random.choices("ABC", w)[0] if sum(w) else "A"
            elif kind == "Image Search":
                self.found = vision.find(p["image"], p["confidence"], p["region"])
                if self.found and p["click"] == "Yes":
                    u32.SetCursorPos(*self.found)
                    self._press("Left")
                port = "True" if self.found else "False"
            elif kind == "Pixel Color Check":
                ok = pixel_ok(p)
                if ok:
                    self.found = (p["x"], p["y"])
                port = "True" if ok else "False"
            elif kind in ("Mouse Click", "Mouse Move"):
                self._mouse(kind, p)
            elif kind == "Mouse Drag":
                self._move((p["x"], p["y"]), True, 200)
                self._button(p["button"], True)
                try:
                    self.wait(0.06)
                    self._move((p["x2"], p["y2"]), True, p["duration"])
                    self.wait(0.06)
                finally:
                    self._button(p["button"], False)
            elif kind == "Mouse Scroll":
                delta = 120 if p["direction"] == "Up" else -120
                for _ in range(p["ticks"]):
                    send(0, data=delta & 0xFFFFFFFF, flags=0x800)
                    if self.wait(0.03):
                        break
            elif kind == "Key Press":
                self._keys(p)
            elif kind == "Type Text":
                for ch in p["text"]:
                    if ch == "\n":
                        send_key("enter"); send_key("enter", True)
                    else:
                        raw = ch.encode("utf-16-le")
                        for i in range(0, len(raw), 2):
                            unit = int.from_bytes(raw[i:i + 2], "little")
                            send(1, scan=unit, flags=4)
                            send(1, scan=unit, flags=6)
                    if self.pause(p):
                        break
            elif kind == "While":
                while self._seen(self._local(node["params"])) == (p["until"] == "Present") and not self.wait(max(self.tick, 0.05)):
                    if self._body(nid, loops):
                        break
                port = "Done"
            elif kind == "Wait For":
                end, ok = time.monotonic() + p["timeout"], False
                while not (ok := self._seen(self._local(node["params"]))) and time.monotonic() < end and not self.wait(0.05):
                    pass
                port = "True" if ok else "False"
            elif kind in ("Mouse Hold", "Mouse Release"):
                self._button(p["button"], kind == "Mouse Hold")
            elif kind == "Relative Move":
                send(0, dx=p["dx"], dy=p["dy"], flags=1)
            elif kind in ("Key Hold", "Key Release"):
                self._keys({**p, "action": "Key Down" if kind == "Key Hold" else "Key Up"})
            elif kind == "Clipboard":
                import pyperclip
                if p["action"] == "Copy text":
                    pyperclip.copy(p["text"])
                elif p["action"] == "Paste":
                    self._keys({"key": "ctrl+v", "action": "Press", "min": 30, "max": 60})
                else:
                    text = pyperclip.paste().strip()
                    self.vars[p["var"]] = int(text) if text.lstrip("-").isdigit() else text
            elif kind == "Variable":
                old = self.vars.get(p["var"], 0)
                self.vars[p["var"]] = p["value"] + (old if p["op"] == "Add" and isinstance(old, int) else 0)
            elif kind == "Sub-Macro":
                if self.depth >= 8:
                    raise RuntimeError("macros are nested too deeply")
                graph, saved = self.loader(p["macro"]), (self.nodes, self.links, self.threads)
                bound, target = self.hwnd, graph.get("target_window")
                self.hwnd = binding.find(target) if target else None
                if target and not self.hwnd:
                    raise RuntimeError("target window not found")
                self.nodes = {n["id"]: n for n in graph["nodes"]}
                self.links = {(a, o): b for a, o, b, *_ in graph["links"]}
                self.threads = self._threads(graph)
                self.depth += 1
                try:
                    for i in [i for i, n in self.nodes.items() if n["type"] == "Trigger"]:
                        self._chain(i, set())
                finally:
                    self.depth -= 1
                    self.nodes, self.links, self.threads = saved
                    self.hwnd = bound
            elif kind == "OCR Search":
                port = "True" if self._ocr(p) else "False"
            elif kind == "Launch App":
                if os.path.exists(p["command"]):
                    os.startfile(p["command"])
                else:
                    subprocess.Popen(p["command"], shell=True)
            elif kind == "Notification":
                self.notify.emit(p["text"])
            elif kind == "Break / Continue":
                raise Flow(p["action"])
            elif kind == "Math Operation":
                old = self.vars.get(p["var"], 0)
                old = old if isinstance(old, int) else 0
                self.vars[p["var"]] = {"Add": old + p["value"], "Subtract": old - p["value"], "Multiply": old * p["value"]}[p["op"]]
            elif kind == "Double Click":
                self._press(p["button"])
                self.wait(p["interval"] / 1000)
                self._press(p["button"])
            elif kind == "Circle / Jitter":
                x = y = 0
                steps, r = max(p["duration"] // 15, 8), p["radius"]
                for s in range(1, steps + 1):
                    a = 2 * math.pi * s / steps
                    nx, ny = (round(r * math.cos(a) - r), round(r * math.sin(a))) if p["mode"] == "Circle" else (random.randint(-r, r), random.randint(-r, r))
                    if s == steps:
                        nx = ny = 0
                    send(0, dx=nx - x, dy=ny - y, flags=1)
                    x, y = nx, ny
                    if self.wait(0.015):
                        break
            elif kind == "Key Combo":
                self._keys({"key": p["combo"], "action": "Press", "min": 40, "max": 80})
            elif kind == "Hold Key Until":
                self._keys({"key": p["key"], "action": "Key Down"})
                self._until(p, True)
                self._keys({"key": p["key"], "action": "Key Up"})
            elif kind == "Wait Until Gone":
                port = "True" if self._until(p, False) else "False"
            elif kind == "Set Clipboard":
                import pyperclip
                pyperclip.copy(p["text"])
            elif kind == "Paste Clipboard":
                self._keys({"key": "ctrl+v", "action": "Press", "min": 30, "max": 60})
            elif kind == "Close / Kill":
                if p["mode"] == "Kill process" and p["name"]:
                    subprocess.run(["taskkill", "/F", "/IM", p["name"]], creationflags=0x08000000)
                else:
                    for h in windows(p["name"])[:1]:
                        u32.PostMessageW(h, 0x10, 0, 0)
            elif kind == "Window Focus":
                for h in windows(p["title"])[:1]:
                    if u32.IsIconic(h):
                        u32.ShowWindow(h, 9)
                    send_key("alt"); u32.SetForegroundWindow(h); send_key("alt", True)
            elif kind == "Play Sound":
                winsound.Beep(max(37, min(p["freq"], 32767)), p["ms"])
            elif kind == "Mouse Pattern":
                self._pattern(p)
            elif kind == "Click Color":
                hit = vision.find_color(p["color"], p["tolerance"], p["region"])
                if hit:
                    self.found = hit
                    u32.SetCursorPos(*hit)
                    send(0, flags=1)
                    self._press(p["button"])
                port = "True" if hit else "False"
            elif kind == "Key Spam":
                self._spam(p)
            elif kind == "Wait For Key":
                port = "True" if self._wait_key(p) else "False"
            elif kind == "Switch":
                if p["source"] == "Random":
                    port = random.choice("123")
                elif p["source"] == "Counter":  # по кругу: 1, 2, 3, 1…
                    n = self.counts[nid] = self.counts.get(nid, 0) + 1
                    port = str((n - 1) % 3 + 1)
                else:
                    v = self.vars.get(p["var"], 0)
                    port = str(v) if v in (1, 2) else "3"
            elif kind == "Cooldown":
                now = time.monotonic()
                ok = now - self.passed.get(nid, -1e18) >= p["seconds"]
                if ok:
                    self.passed[nid] = now
                port = "True" if ok else "False"
            elif kind == "Count Images":
                found = self.vars[p["var"]] = vision.count(p["image"], p["confidence"], p["region"])
                port = "True" if found >= p["n"] else "False"
            elif kind == "Screenshot":
                self.shots.mkdir(exist_ok=True)
                stamp = time.strftime("%Y-%m-%d_%H-%M-%S") + f"_{time.time_ns() // 1_000_000 % 1000:03d}"
                vision.save(str(self.shots / f"{stamp}.png"), p["region"])
            elif kind == "Media Control":
                vk = MEDIA[p["action"]]
                for _ in range(max(p["times"], 1)):
                    send(1, vk=vk, flags=1)
                    send(1, vk=vk, flags=3)
                    if self.wait(0.03):
                        break
            elif kind == "HTTP Request":
                port = "True" if self._http(p) else "False"
            elif kind == "Stop Macro":
                self.stop()
            if self.wait(self.tick):
                return
            key = (nid, port)
            nid = self.links.get(key)
            thread = self.threads.get(key)
            if thread and nid:
                if thread["mode"] == "count" and done.get(key, 0) >= thread["count"]:
                    done[key] = 0
                    return
                done[key] = done.get(key, 0) + 1
                if self.wait(max(thread["delay"], 2) / 1000):  # не меньше 2 мс, чтобы не грузить процессор
                    return
                if self.mode == "Hold" and not is_pressed(self.nodes[self.only]["params"].get("hotkey")):
                    return

    def _pattern(self, p):
        r, step = max(p["radius"], 1), max(p["step"], 2)
        if p["pattern"] == "Spiral":
            points, angle = [(0, 0)], 0.0
            while (d := step * angle / (2 * math.pi)) <= r:
                points.append((d * math.cos(angle), d * math.sin(angle)))
                angle += step / max(d, step)
        else:  # змейкой по квадрату
            line = list(range(-r, r + 1, step))
            points = [(x, y) for row, y in enumerate(line) for x in (line[::-1] if row % 2 else line)]
        for dx, dy in points:
            u32.SetCursorPos(round(p["x"] + dx), round(p["y"] + dy))
            send(0, flags=1)
            if self.wait(max(p["delay"], 1) / 1000):
                return

    def _spam(self, p):
        keys = parts(p["key"])
        if not keys:
            return
        period = 1 / min(max(p["cps"], 1), 200)
        end = time.monotonic() + p["duration"] / 1000
        ctypes.windll.winmm.timeBeginPeriod(1)  # иначе пауза Windows не короче ~15 мс
        try:
            due = time.monotonic()
            while time.monotonic() < end and not self.stop_event.is_set():
                for k in keys:
                    send_key(k)
                    self.held.add(k)
                self.wait(period / 2)
                for k in reversed(keys):
                    send_key(k, up=True)
                    self.held.discard(k)
                due += period
                self.wait(max(0, due - time.monotonic()))
        finally:
            ctypes.windll.winmm.timeEndPeriod(1)

    def _wait_key(self, p):
        if not clean(p["key"]):
            return False
        end = time.monotonic() + p["timeout"] if p["timeout"] else float("inf")
        released = False  # уже зажатая клавиша не считается новым нажатием
        while time.monotonic() < end and not self.stop_event.is_set():
            down = is_pressed(p["key"])
            if down and released:
                return True
            released = released or not down
            self.wait(0.01)
        return False

    def _http(self, p):
        url, body = p["url"].strip(), p["body"]
        for name, value in self.vars.items():
            url = url.replace("{" + name + "}", urllib.parse.quote(str(value), safe=""))
            body = body.replace("{" + name + "}", str(value))
        if not url.lower().startswith(("http://", "https://")):
            return False
        headers = {"User-Agent": "MacroFlow/1.0"}
        data = None
        if p["method"] == "POST":
            data = body.encode()
            kind = "application/json" if body.lstrip().startswith(("{", "[")) else "application/x-www-form-urlencoded"
            headers["Content-Type"] = kind + "; charset=utf-8"
        try:
            url = urllib.parse.quote(url, safe=":/?&=%#+,;@!$'()*[]-._~")
            with urllib.request.urlopen(urllib.request.Request(url, data, headers, method=p["method"]), timeout=10) as reply:
                return 200 <= reply.status < 300
        except Exception:  # сеть не должна ронять макрос: идём по ветке Failed
            return False

    def _body(self, nid, loops):
        try:
            self._chain(self.links.get((nid, "Body")), loops | {nid})
        except Flow as f:
            return f.args[0] == "Break"
        return False

    def _until(self, p, present):
        end = time.monotonic() + p["timeout"]
        while time.monotonic() < end and not self.stop_event.is_set():
            if self._seen(p) == present:
                return True
            self.wait(0.05)
        return False

    def _move(self, to, human, ms):
        if human:
            pt = wt.POINT()
            u32.GetCursorPos(ctypes.byref(pt))
            a, b = (pt.x, pt.y), to
            spread = max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 0.2
            c1, c2 = [[a[i] + (b[i] - a[i]) * t + random.uniform(-spread, spread) for i in (0, 1)] for t in (0.3, 0.7)]
            steps = max(int(ms / 10), 1)
            for s in range(1, steps + 1):
                t = s / steps
                t = t * t * (3 - 2 * t)
                u = 1 - t
                u32.SetCursorPos(*[round(u**3 * a[i] + 3*u*u*t * c1[i] + 3*u*t*t * c2[i] + t**3 * b[i]) for i in (0, 1)])
                send(0, flags=1)
                if self.wait(0.01):
                    return
        u32.SetCursorPos(*to)
        send(0, flags=1)

    def _press(self, button, hold=None):
        self._button(button, True)
        try:
            self.wait(hold or random.uniform(0.02, 0.05))
        finally:
            self._button(button, False)

    def _button(self, name, press):
        down, up, data = BUTTONS[name]
        send(0, data=data, flags=down if press else up)
        (self.buttons.add if press else self.buttons.discard)(name)

    def _find(self, p):
        return vision.find(p["image"], p["confidence"], p["region"])

    def _seen(self, p):
        if p["what"] == "Image":
            hit = self._find(p)
        else:
            hit = (p["x"], p["y"]) if pixel_ok(p) else None
        self.found = hit or self.found
        return bool(hit)

    def _ocr(self, p):
        import winocr
        img, left, top = vision.grab(p["region"])
        result = winocr.recognize_cv2_sync(img, p["lang"])
        want = p["text"].lower()
        for line in result["lines"]:
            text = " ".join(w["text"] for w in line["words"])
            if want and want in text.lower():
                r = line["words"][0]["bounding_rect"]
                self.found = (int(left + r["x"] + r["width"] / 2), int(top + r["y"] + r["height"] / 2))
                return True
        return False

    def _mouse(self, kind, p):
        xy = (p["x"], p["y"])
        if p["target"] == "Found image":
            if not self.found:
                return
            xy = self.found
        r = p["offset"]
        xy = (xy[0] + random.randint(-r, r), xy[1] + random.randint(-r, r))
        self._move(xy, p["motion"] == "Human", p["duration"])
        if kind == "Mouse Move":
            return
        for _ in range(p["count"]):
            self._press(p["button"], p["hold"] / 1000 if p["action"] == "Hold" else None)
            if p["action"] == "Double":
                self.wait(0.06)
                self._press(p["button"])
            if self.wait(0.05):
                return

    def _keys(self, p):
        keys, action = parts(p["key"]), p["action"]
        if action != "Key Up":
            for k in keys:
                send_key(k)
                self.held.add(k)
        if action == "Press":
            self.pause(p)
        if action != "Key Down":
            for k in reversed(keys):
                send_key(k, up=True)
                self.held.discard(k)
