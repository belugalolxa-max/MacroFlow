"""Целевое окно: список, поиск, фокус и координаты клиентской области."""
import ctypes, os
from ctypes import wintypes as wt

u32, k32, dwm = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"), ctypes.WinDLL("dwmapi")
u32.GetForegroundWindow.restype = u32.GetAncestor.restype = u32.WindowFromPoint.restype = wt.HWND
u32.GetAncestor.argtypes = [wt.HWND, wt.UINT]
u32.WindowFromPoint.argtypes = [wt.POINT]
k32.OpenProcess.restype = wt.HANDLE
k32.CloseHandle.argtypes = [wt.HANDLE]
k32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
ENUM = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
SHELL = {"Progman", "WorkerW", "Shell_TrayWnd", "Windows.UI.Core.CoreWindow"}

def info(h):
    """{"title", "cls", "exe"} окна: это и сохраняется в JSON макроса."""
    title, cls = ctypes.create_unicode_buffer(512), ctypes.create_unicode_buffer(256)
    u32.GetWindowTextW(h, title, 512)
    u32.GetClassNameW(h, cls, 256)
    pid, exe = wt.DWORD(), ""
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    proc = k32.OpenProcess(0x1000, False, pid.value)
    if proc:
        buf, size = ctypes.create_unicode_buffer(520), wt.DWORD(520)
        if k32.QueryFullProcessImageNameW(proc, 0, buf, ctypes.byref(size)):
            exe = os.path.basename(buf.value).lower()
        k32.CloseHandle(proc)
    return {"title": title.value, "cls": cls.value, "exe": exe}

def usable(h):
    """Видимое окно приложения: без пустых, служебных, скрытых DWM и своих."""
    pid, cloaked = wt.DWORD(), wt.DWORD()
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    if pid.value == os.getpid() or not u32.IsWindowVisible(h) or not u32.GetWindowTextLengthW(h):
        return False
    dwm.DwmGetWindowAttribute(wt.HWND(h), 14, ctypes.byref(cloaked), 4)
    if cloaked.value or u32.GetWindowLongW(h, -20) & 0x80:  # WS_EX_TOOLWINDOW
        return False
    return info(h)["cls"] not in SHELL

def windows():
    found = []
    @ENUM
    def each(h, _):
        if usable(h):
            found.append((h, info(h)))
        return True
    u32.EnumWindows(each, 0)
    return found

def find(target):
    """Заголовки меняются (браузер), поэтому: точный заголовок, затем тот же exe и класс окна."""
    same = [(h, i) for h, i in windows() if (i["exe"], i["cls"]) == (target.get("exe"), target.get("cls"))]
    exact = [h for h, i in same if i["title"] == target.get("title")]
    return (exact or [h for h, _ in same] or [None])[0]

def at_cursor():
    p = wt.POINT()
    u32.GetCursorPos(ctypes.byref(p))
    h = u32.GetAncestor(u32.WindowFromPoint(p), 2)  # GA_ROOT
    return h if h and usable(h) else None

def client(h):
    """(x, y, w, h) клиентской области в экранных пикселях."""
    p, r = wt.POINT(0, 0), wt.RECT()
    u32.ClientToScreen(wt.HWND(h), ctypes.byref(p))
    u32.GetClientRect(wt.HWND(h), ctypes.byref(r))
    return p.x, p.y, r.right, r.bottom

def origin(target):
    """Левый верхний угол клиентской области; (0, 0) без цели, None если окна нет или оно свёрнуто."""
    if not target:
        return 0, 0
    h = find(target)
    return None if not h or u32.IsIconic(wt.HWND(h)) else client(h)[:2]

def alive(h):
    return bool(u32.IsWindow(wt.HWND(h)))

def focused(h):
    fg = u32.GetForegroundWindow()
    return bool(fg) and (fg == h or u32.GetAncestor(fg, 3) == h)  # и диалоги этого окна

def focus(h):
    if u32.IsIconic(wt.HWND(h)):
        u32.ShowWindow(wt.HWND(h), 9)
    u32.keybd_event(0x12, 0, 0, 0)  # Alt: иначе Windows не отдаёт фокус
    u32.SetForegroundWindow(wt.HWND(h))
    u32.keybd_event(0x12, 0, 2, 0)

def shift(params, dx, dy):
    """Копия параметров ноды со сдвинутыми точками и областью."""
    p, unset = dict(params), params.get("unset", [])
    for kx, ky in (("x", "y"), ("x2", "y2")):
        if kx in p and ky in p and kx not in unset:
            p[kx], p[ky] = p[kx] + dx, p[ky] + dy
    if p.get("region"):
        r = p["region"]
        p["region"] = [r[0] + dx, r[1] + dy, r[2], r[3]]
    return p
