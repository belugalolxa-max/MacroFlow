from functools import lru_cache
from heapq import heappush, heappop
from math import hypot, cos, sin, radians
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QLinearGradient, QColor, QPainterPath, QPen, QPixmap, QPainterPathStroker, QFont, QFontMetricsF, QPainter
from PySide6.QtWidgets import QGraphicsItem, QGraphicsPathItem
from ui.icons import renderer
from ui import fonts
from ui.tooltip import tips
from ui.i18n import T
from ui.loop import RING, color_at, blend, slices, stroke, pulse

DELAY = [("min", "Delay from, ms", 500), ("max", "Delay to, ms", 800)]
BTN = ("button", "Button", "Left", ["Left", "Right", "Middle", "X1", "X2"])
IMG = [("image", "Image", "", "image"), ("confidence", "Confidence %", 85), ("region", "Search area", None, "region")]
KEY = [("key", "Key", "shift")]
XY = [("x", "X", 960), ("y", "Y", 540), ("pick", "Point", None, "pick")]
COLOR = XY + [("color", "Color", "#ff0000"), ("tolerance", "Tolerance", 15)]
MOVE = [("target", "Target", "Coords", ["Coords", "Found image"])] + XY + [("offset", "Random ±px", 5),
        ("motion", "Motion", "Instant", ["Instant", "Human"]), ("duration", "Move time, ms", 300)]
TITLE = [("title", "Window title contains", "")]
# тип: (цвет, значок, категория, выходы, поля)
G, B, K, L, V, S = "#3fbf6f", "#3d8bfd", "#2fc4c4", "#f08c35", "#9b6cf0", "#d65db1"
TYPES = {
    "Trigger": (G, "zap", "Triggers", ["out"], [("hotkey", "Hotkey", "F6"), ("mode", "Mode", "Press", ["Press", "Hold", "Toggle"])]),
    "Pixel Trigger": (G, "pixel", "Triggers", ["out"], COLOR),
    "Window Trigger": (G, "window", "Triggers", ["out"], TITLE),
    "Mouse Click": (B, "click", "Mouse", ["out"], [BTN, ("action", "Action", "Single", ["Single", "Double", "Hold"]), ("hold", "Hold, ms", 500)] + MOVE + [("count", "Click count", 1)]),
    "Mouse Move": (B, "move", "Mouse", ["out"], MOVE),
    "Mouse Drag": (B, "drag", "Mouse", ["out"], [BTN] + XY + [("x2", "To X", 1100), ("y2", "To Y", 540), ("pick2", "End point", None, "pick2"), ("duration", "Drag time, ms", 400)]),
    "Mouse Scroll": (B, "scroll", "Mouse", ["out"], [("direction", "Direction", "Down", ["Up", "Down"]), ("ticks", "Ticks", 3)]),
    "Key Press": (K, "key", "Keyboard", ["out"], [("key", "Key (ctrl+c)", "e"), ("action", "Action", "Press", ["Press", "Key Down", "Key Up"]), ("min", "Hold from, ms", 40), ("max", "Hold to, ms", 90)]),
    "Type Text": (K, "text", "Keyboard", ["out"], [("text", "Text", "hello"), ("min", "Char delay from, ms", 40), ("max", "Char delay to, ms", 120)]),
    "Delay": (L, "clock", "Logic", ["out"], DELAY),
    "Loop": (S, "loop", "Logic", ["Body", "Done"], [("count", "Repeats (0 = ∞)", 0)]),
    "Condition": (L, "branch", "Logic", ["True", "False"], [("check", "If", "Count < N", ["Count < N", "Count >= N", "Every N-th", "Last search found"]), ("n", "N", 5)]),
    "Random Branch": (L, "random", "Logic", ["A", "B", "C"], [("a", "Chance A, %", 50), ("b", "Chance B, %", 30), ("c", "Chance C, %", 20)]),
    "Image Search": (V, "image", "Vision", ["True", "False"], [("image", "Image", "", "image"), ("confidence", "Confidence %", 85), ("region", "Search area", None, "region"), ("click", "Auto-click center", "No", ["No", "Yes"])]),
    "Pixel Color Check": (V, "drop", "Vision", ["True", "False"], COLOR),
    "Window Focus": (S, "window", "System", ["out"], TITLE),
    "Play Sound": (S, "sound", "System", ["out"], [("freq", "Frequency, Hz", 880), ("ms", "Length, ms", 200)]),
    "Stop Macro": ("#e5534b", "stop", "System", [], []),
}
SEE = [("what", "Watch", "Pixel", ["Pixel", "Image"])] + COLOR + IMG
TYPES.update({
    "Image Trigger": (G, "image", "Triggers", ["out"], IMG),
    "Timer Trigger": (G, "timer", "Triggers", ["out"], [("every", "Every", 30), ("unit", "Unit", "Seconds", ["Seconds", "Minutes"])]),
    "Mouse Hold": (B, "hold", "Mouse", ["out"], [BTN]),
    "Mouse Release": (B, "release", "Mouse", ["out"], [BTN]),
    "Relative Move": (B, "relative", "Mouse", ["out"], [("dx", "dX, px", 0), ("dy", "dY, px", 50)]),
    "Key Hold": (K, "key", "Keyboard", ["out"], KEY),
    "Key Release": (K, "release", "Keyboard", ["out"], KEY),
    "Clipboard": (K, "clip", "Keyboard", ["out"], [("action", "Action", "Copy text", ["Copy text", "Paste", "Read to variable"]), ("text", "Text", ""), ("var", "Variable", "clip")]),
    "While": (S, "loop", "Logic", ["Body", "Done"], [("until", "Repeat while", "Present", ["Present", "Absent"])] + SEE),
    "Variable": (L, "var", "Logic", ["out"], [("var", "Name", "count"), ("op", "Operation", "Add", ["Set", "Add"]), ("value", "Value", 1)]),
    "Sub-Macro": (S, "sub", "Logic", ["out"], [("macro", "Macro", "", "macro")]),
    "Wait For": (V, "wait", "Vision", ["True", "False"], SEE + [("timeout", "Timeout, s", 10)]),
    "OCR Search": (V, "ocr", "Vision", ["True", "False"], [("text", "Find text", ""), ("lang", "Language", "en", ["en", "ru", "tr"]), ("region", "Search area", None, "region")]),
    "Launch App": (S, "launch", "System", ["out"], [("command", "Path or command", "notepad")]),
    "Notification": (S, "bell", "System", ["out"], [("text", "Message", "Done")]),
})
TYPES["Condition"] = (L, "branch", "Logic", ["True", "False"], [("check", "If", "Count < N", ["Count < N", "Count >= N", "Every N-th", "Last search found", "Var > N", "Var < N", "Var = N"]), ("var", "Variable", "count"), ("n", "N", 5)])
UNTIL = SEE + [("timeout", "Timeout, s", 30)]
TYPES.update({
    "Color Area Trigger": (G, "pixel", "Triggers", ["out"], [("region", "Search area", None, "region"), ("percent", "Changed, %", 5)]),
    "Circle / Jitter": (B, "random", "Mouse", ["out"], [("mode", "Mode", "Circle", ["Circle", "Jitter"]), ("radius", "Radius, px", 15), ("duration", "Duration, ms", 800)]),
    "Double Click": (B, "click", "Mouse", ["out"], [BTN, ("interval", "Interval, ms", 80)]),
    "Key Combo": (K, "key", "Keyboard", ["out"], [("combo", "Combo", "ctrl+shift+s", "combo")]),
    "Hold Key Until": (K, "wait", "Keyboard", ["out"], KEY + UNTIL),
    "Set Clipboard": (K, "clip", "System", ["out"], [("text", "Text", "")]),
    "Paste Clipboard": (K, "clip", "System", ["out"], []),
    "Break / Continue": (S, "stop", "Logic", [], [("action", "Action", "Break", ["Break", "Continue"])]),
    "Math Operation": (L, "var", "Logic", ["out"], [("var", "Variable", "count"), ("op", "Operation", "Add", ["Add", "Subtract", "Multiply"]), ("value", "Value", 1)]),
    "Comment": ("#eab308", "text", "Logic", [], [("text", "Text", "Note"), ("color", "Color", "#eab308")]),
    "Wait Until Gone": (V, "wait", "Vision", ["True", "False"], UNTIL),
    "Close / Kill": (S, "x", "System", ["out"], [("mode", "Mode", "Close window", ["Close window", "Kill process"]), ("name", "Window or process.exe", "")]),
})
NAMES = {"Trigger": "Hotkey Trigger"}
PORTS = {"Wait Until Gone": {"True": "Gone", "False": "Timeout"}, "Wait For": {"True": "Found", "False": "Timeout"}, "OCR Search": {"True": "Found", "False": "Not Found"}, "While": {"Done": "Completed"}, "Image Search": {"True": "Found", "False": "Not Found"}, "Pixel Color Check": {"True": "Match", "False": "No Match"}, "Loop": {"Done": "Completed"}}

def defaults(kind):
    return {f[0]: f[2] for f in TYPES[kind][4] if not f[0].startswith("pick")}

WORLD = QRectF(-5000, -5000, 10000, 10000)

SIDES = {"L": (-1, 0), "R": (1, 0), "T": (0, -1), "B": (0, 1)}
OPPOSITE = {"L": "R", "R": "L", "T": "B", "B": "T"}

def font(family, size, weight=QFont.Normal):
    f = QFont(family, size, weight)
    f.setHintingPreference(QFont.PreferNoHinting)
    return f

@lru_cache(maxsize=2048)
def _glyphs(text, key):
    f = QFont()
    f.fromString(key)
    f.setHintingPreference(QFont.PreferNoHinting)
    path = QPainterPath()
    path.addText(0, 0, f, text)
    return path

def draw_text(g, rect, flags, text, f, color="white"):
    """Текст контурами: не зависит от хинтинга и растрового кэша глифов, буквы не пляшут при зуме."""
    m = QFontMetricsF(f)
    lines = []
    for part in str(text).split("\n"):
        if flags & Qt.TextWordWrap:
            line = ""
            for word in part.split():
                joined = f"{line} {word}".strip()
                if line and m.horizontalAdvance(joined) > rect.width():
                    lines.append(line)
                    line = word
                else:
                    line = joined
            lines.append(line)
        else:
            lines.append(part)
    y = rect.top()
    if flags & Qt.AlignVCenter:
        y += (rect.height() - m.height() * len(lines)) / 2
    for line in lines:
        line = m.elidedText(line, Qt.ElideRight, rect.width())
        free = rect.width() - m.horizontalAdvance(line)
        x = rect.left() + (free if flags & Qt.AlignRight else free / 2 if flags & Qt.AlignHCenter else 0)
        g.fillPath(_glyphs(line, f.toString()).translated(x, y + m.ascent()), QColor(color))
        y += m.height()

class Node(QGraphicsItem):
    W = 210

    def __init__(self, data):
        super().__init__()
        self.data_, self.links, self.active, self.glow = data, [], False, 0.0
        data["params"] = {**defaults(data["type"]), **data["params"]}
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemSendsGeometryChanges)
        self.setPos(data["x"], data["y"])
        self.setCacheMode(QGraphicsItem.NoCache)
        self.setAcceptHoverEvents(True)

    @property
    def H(self):
        if self.data_["type"] == "Image Search":
            return 190
        return {2: 104, 3: 124}.get(len(self.outputs()), 80)

    def outputs(self):
        return TYPES[self.data_["type"]][3]

    def pins(self):
        """Сторона -> имя выхода (None: только вход)."""
        outs = self.outputs()
        if self.data_["type"] == "Comment":
            return {}
        if len(outs) < 2:
            return {s: outs[0] if outs else None for s in "RBLT"}
        d = dict(zip("RBT", outs))
        return {**{s: None for s in "LT"}, **d}

    def can_out(self, side):
        return self.pins().get(side)

    def can_in(self, side):
        return side in self.pins() and not self.data_["type"].endswith("Trigger")

    def card(self):
        return QRectF(self.x(), self.y(), self.W, self.H)

    def anchor(self, side):
        x, y = SIDES[side]
        return QPointF(self.W / 2 * (1 + x), self.H / 2 * (1 + y))

    def side_of(self, port):
        return next((s for s, name in self.pins().items() if name == port), "R")

    def draw_pins(self, g, color, labels):
        outs, kind = self.outputs(), self.data_["type"]
        for side, name in self.pins().items():
            pt = self.anchor(side)
            if labels and name and len(outs) > 1:
                text = T(PORTS.get(kind, {}).get(name, name))
                box, align = {"R": (QRectF(pt.x() - 108, pt.y() - 9, 98, 18), Qt.AlignRight),
                              "B": (QRectF(pt.x() - 60, pt.y() - 24, 120, 16), Qt.AlignHCenter),
                              "T": (QRectF(pt.x() - 60, pt.y() + 6, 120, 16), Qt.AlignHCenter)}[side]
                draw_text(g, box, align | Qt.AlignVCenter, text, font(fonts.UI, 9))
            dot = QColor("#f08c35") if name in ("False", "Done") else color
            g.setPen(QPen(dot, 1.5))
            g.setBrush(dot if name else QColor("#16181D"))
            g.drawEllipse(pt, 5, 5)

    def boundingRect(self):
        return QRectF(-10, -10, self.W + 20, self.H + 20)

    def summary(self):
        p, lines = self.data_["params"], []
        if self.data_["type"] == "Comment":
            return p["text"]
        for key, label, default, *extra in TYPES[self.data_["type"]][4]:
            v = p.get(key)
            if key in ("x", "y", "region", "target", "motion") or key.startswith("pick") or v in ("", None):
                continue
            if key == "image":
                v = v.replace("\\", "/").split("/")[-1][:14]
            text = T(str(v)) if extra and isinstance(extra[0], list) else str(v)  # свой текст пользователя не переводим
            lines.append(f"{T(label)}: {text[:18]}")
        if "x" in p and p.get("target", "Coords") == "Coords":
            lines.insert(0, f"X: {p['x']}, Y: {p['y']}")
        if p.get("unset") and p.get("target") != "Found image" and p.get("what") != "Image":
            lines.insert(0, T("Point not set"))
        return "\n".join(lines[:2])

    def paint(self, g, opt, widget=None):
        g.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        color, icon = QColor(TYPES[self.data_["type"]][0]), TYPES[self.data_["type"]][1]
        fill = QColor(color)
        fill.setAlpha(55)
        box = QRectF(0, 0, self.W, self.H)
        g.setBrush(QColor("#1d2026")); g.setPen(Qt.NoPen); g.drawRoundedRect(box, 10, 10)
        g.setBrush(fill)
        g.setPen(QPen(color, 3.5 if self.isSelected() else 1.3))
        g.drawRoundedRect(box, 10, 10)
        if self.glow:  # неоновый ореол: только векторные обводки, без эффектов и кэша
            g.setBrush(Qt.NoBrush)
            for width, alpha in ((16, 30), (11, 55), (7, 95), (3, 255)):
                g.setPen(QPen(QColor(0, 255, 200, round(alpha * self.glow)), width))
                g.drawRoundedRect(box, 10, 10)
        top3 = 14 if len(self.outputs()) == 3 else 0
        kind = self.data_["type"]
        name = T(NAMES.get(kind, kind))
        title = font(fonts.UI, 10, QFont.DemiBold)
        if opt.levelOfDetailFromTransform(g.worldTransform()) < 0.55:
            title.setPointSize(14)
            renderer(icon).render(g, QRectF(12, self.H / 2 - 12, 24, 24))
            draw_text(g, QRectF(46, 4, self.W - 54, self.H - 8), Qt.AlignVCenter | Qt.TextWordWrap, name, title)
            self.draw_pins(g, color, False)
            return
        renderer(icon).render(g, QRectF(12, 11 + top3, 16, 16))
        draw_text(g, QRectF(34, 8 + top3, self.W - 40, 22), Qt.AlignVCenter, name, title)
        summary = self.summary()
        small = font(fonts.MONO if any(ch.isdigit() for ch in summary) else fonts.UI, 9)
        top = 34 + top3
        if kind == "Image Search":
            area = QRectF(12, 36, self.W - 80, 80)
            g.fillRect(area, QColor("#15171c"))
            pix = QPixmap(self.data_["params"]["image"])
            if not pix.isNull():  # исходник рисуем сразу в нужный прямоугольник, без промежуточного уменьшения
                k = min(area.width() / pix.width(), area.height() / pix.height())
                target = QRectF(0, 0, pix.width() * k, pix.height() * k)
                target.moveCenter(area.center())
                g.drawPixmap(target, pix, QRectF(pix.rect()))
            top = 126
        draw_text(g, QRectF(12, top, self.W - (90 if len(self.outputs()) > 1 else 20), 42), Qt.AlignTop, summary, small, "#dde1ea")
        self.draw_pins(g, color, True)

    def hoverEnterEvent(self, e):
        kind = self.data_["type"]
        tips.schedule((NAMES.get(kind, kind), "n:" + kind))

    def hoverLeaveEvent(self, e):
        tips.hide()

    def clamp(self, pos):
        view = self.scene().views()[0]
        s, z, t = view.safe_rect(), view.transform().m11(), view.viewportTransform()
        q = t.map(pos)
        q = QPointF(max(s.left(), min(q.x(), s.right() - self.W * z)), max(s.top(), min(q.y(), s.bottom() - self.H * z)))
        return t.inverted()[0].map(q)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange:
            return self.clamp(value) if self.scene() and self.scene().mouseGrabberItem() else value
        if change == QGraphicsItem.ItemPositionHasChanged:
            for link in self.links:
                link.refresh()
        return super().itemChange(change, value)

def _crosses(p, q, r):
    """Проходит ли отрезок pq внутри прямоугольника (касание границы не считается)."""
    t0, t1 = 0.0, 1.0
    for start, d, lo, hi in ((p.x(), q.x() - p.x(), r.left(), r.right()), (p.y(), q.y() - p.y(), r.top(), r.bottom())):
        if abs(d) < 1e-9:
            if not lo < start < hi:
                return False
        else:
            a, b = sorted(((lo - start) / d, (hi - start) / d))
            t0, t1 = max(t0, a), min(t1, b)
    return t1 - t0 > 1e-9

def _route(a, u, b, v, cards, m):
    """Кратчайший прямоугольный обход карточек с отступом m (Дейкстра по сетке) или None."""
    walls = [r.adjusted(-m + 0.01, -m + 0.01, m - 0.01, m - 0.01) for r in cards]  # допуск на округление
    s, t = a + u * m, b + v * m if v is not None else b
    if any(w.left() < p.x() < w.right() and w.top() < p.y() < w.bottom() for w in walls for p in (s, t)):
        return None
    xs = sorted({s.x(), t.x(), (s.x() + t.x()) / 2, *[x for w in walls for x in (w.left(), w.right())]})
    ys = sorted({s.y(), t.y(), (s.y() + t.y()) / 2, *[y for w in walls for y in (w.top(), w.bottom())]})
    start, goal = (xs.index(s.x()), ys.index(s.y())), (xs.index(t.x()), ys.index(t.y()))
    last = (int(v.x()), int(v.y())) if v is not None else None  # с этой стороны в цель не зайти
    queue, seen = [(0, start, (int(u.x()), int(u.y())), [start])], set()
    while queue:
        cost, node, way, trail = heappop(queue)
        if node == goal and way != last:
            return [a, *[QPointF(xs[i], ys[j]) for i, j in trail], b]
        if (node, way) in seen:
            continue
        seen.add((node, way))
        for dx, dy in SIDES.values():
            i, j = node[0] + dx, node[1] + dy
            if (dx, dy) == (-way[0], -way[1]) or not (0 <= i < len(xs) and 0 <= j < len(ys)):
                continue
            p, q = QPointF(xs[node[0]], ys[node[1]]), QPointF(xs[i], ys[j])
            if any(_crosses(p, q, w) for w in walls):
                continue
            step = abs(q.x() - p.x()) + abs(q.y() - p.y()) + (40 if (dx, dy) != way else 0)
            heappush(queue, (cost + step, (i, j), (dx, dy), trail + [(i, j)]))
    return None

def _rounded(points, radius):
    """Ломаная со скруглёнными кривыми Безье углами."""
    pts = [points[0]]
    for p in points[1:]:
        if (p - pts[-1]).manhattanLength() < 0.5:
            continue
        if len(pts) > 1:
            d1, d2 = pts[-1] - pts[-2], p - pts[-1]
            if abs(d1.x() * d2.y() - d1.y() * d2.x()) < 0.5 and d1.x() * d2.x() + d1.y() * d2.y() > 0:
                pts[-1] = p
                continue
        pts.append(p)
    path = QPainterPath(pts[0])
    for i in range(1, len(pts) - 1):
        c, before, after = pts[i], pts[i - 1] - pts[i], pts[i + 1] - pts[i]
        n1, n2 = hypot(before.x(), before.y()), hypot(after.x(), after.y())
        r = min(radius, n1 if i == 1 else n1 / 2, n2 if i == len(pts) - 2 else n2 / 2)
        path.lineTo(c + before * (r / n1))
        path.quadTo(c, c + after * (r / n2))
    path.lineTo(pts[-1])
    return path

def wire(a, sa, b, sb, src, dst=None):
    """Нить от пина a (сторона sa) к b. src и dst: карточки, которые нельзя пересекать.
    dst=None: конец ещё тянут мышью."""
    u, v = QPointF(*SIDES[sa]), QPointF(*SIDES[sb])
    cards = [r for r in (src, dst) if r is not None]
    inner = [r.adjusted(1, 1, -1, -1) for r in cards]
    d = min(max(hypot(b.x() - a.x(), b.y() - a.y()) / 2, 40), 160)
    path = QPainterPath(a)
    path.cubicTo(a + u * d, b + v * d, b)
    poly = [p for part in path.toSubpathPolygons() for p in part]
    if not any(_crosses(p, q, r) for p, q in zip(poly, poly[1:]) for r in inner):
        return path
    for m in (24, 10, 3):  # ноды стоят тесно: уменьшаем отступ
        points = _route(a, u, b, v if dst is not None else None, cards, m)
        if points:
            return _rounded(points, m * 2.5)
    return path  # карточки наложены друг на друга или курсор внутри карточки

class Link(QGraphicsPathItem):
    def __init__(self, src, port, dst, ss=None, ds="L", loop=None):
        super().__init__()
        self.loop, self.ring, self.hot, self.phase = loop, None, False, 0  # phase: пройденный путь анимации, px
        self.waits = []  # ноды Delay внутри кольца (только у замыкающей нити)
        self.setAcceptHoverEvents(True)
        self.src, self.port, self.dst = src, port, dst
        self.ss, self.ds = ss or src.side_of(port), ds
        src.links.append(self); dst.links.append(self)
        self.setZValue(-1)
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.refresh()

    def refresh(self):
        self.tiles = self.parts = None
        self.setPath(wire(self.src.mapToScene(self.src.anchor(self.ss)), self.ss,
                          self.dst.mapToScene(self.dst.anchor(self.ds)), self.ds, self.src.card(), self.dst.card()))

    @property
    def cycle(self):
        """Настройки кольца, в которое входит нить (общие для всех его нитей), или None."""
        return self.loop or (self.ring.loop if self.ring else None)

    def badge_text(self):
        c = self.cycle
        value = f"{c['count']}x" if c["mode"] == "count" else "∞"
        return value if self.path().length() < 80 else "↻ " + value  # короткая нить: компактный бейдж

    def badge(self):
        r = QRectF(0, 0, max(26, 9 * len(self.badge_text()) + 18), 22)
        r.moveCenter(self.path().pointAtPercent(0.5))
        return r

    def animate(self):
        """Помечает грязной только узкую полосу вдоль нити и бейдж, а не весь её прямоугольник."""
        if self.tiles is None:
            path = self.path()
            count = max(1, int(path.length() // 48) + 1)
            pts = [path.pointAtPercent(i / (count * 2)) for i in range(count * 2 + 1)]
            self.tiles = [QRectF(pts[i], pts[i + 1]).normalized().united(QRectF(pts[i + 1], pts[i + 2]).normalized())
                          .adjusted(-10, -10, 10, 10) for i in range(0, count * 2, 2)]
        for tile in self.tiles:
            self.update(tile)
        if self.cycle:
            self.update(self.badge().adjusted(-4, -4, 4, 4))

    def boundingRect(self):
        r = super().boundingRect().adjusted(-10, -10, 10, 10)
        return r.united(self.badge().adjusted(-4, -4, 4, 4)) if self.cycle else r

    def shape(self):
        s = QPainterPathStroker()
        s.setWidth(12)
        area = s.createStroke(self.path())
        if self.cycle:
            pill = QPainterPath()
            pill.addRoundedRect(self.badge(), 11, 11)
            area = area.united(pill)
        return area

    def paint(self, g, opt, widget=None):
        g.setBrush(Qt.NoBrush)
        path = self.path()
        if self.parts is None:
            self.parts = slices(path)
        length, points, parts = self.parts
        if self.cycle:
            color = lambda d: color_at(RING, d, self.phase)
        else:
            color = blend(TYPES[self.src.data_["type"]][0], TYPES[self.dst.data_["type"]][0], length)
        if self.isSelected():
            color = lambda d: QColor("white")
        if self.hot:  # свечение под активной нитью
            stroke(g, parts, color, 10, 60)
        elif self.cycle:  # лёгкий неоновый ореол кольца
            stroke(g, parts, color, 8, 35)
        stroke(g, parts, color, 3)
        if not self.cycle:
            pulse(g, length, points, color, self.phase)
        if not self.cycle:
            return
        dash = QPen(QColor(255, 255, 255, 230 if self.hot else 90), 2, Qt.CustomDashLine, Qt.RoundCap)
        dash.setDashPattern([3, 9]); dash.setDashOffset(-self.phase / 2)  # смещение в толщинах пера (2 px)
        g.setPen(dash); g.drawPath(path)
        d = self.phase % 70 + 8
        while d < length - 6:  # стрелки бегут в сторону возврата, цвет берут со своего участка
            t = path.percentAtLength(d)
            p, ang = path.pointAtPercent(t), radians(path.angleAtPercent(t))
            g.setPen(QPen(color(d), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            for turn in (2.5, -2.5):
                g.drawLine(p, p + QPointF(cos(ang + turn), -sin(ang + turn)) * 7)
            d += 70
        box = self.badge()
        glass = QLinearGradient(box.topLeft(), box.bottomLeft())
        glass.setColorAt(0, QColor(70, 82, 100, 235)); glass.setColorAt(0.45, QColor(26, 30, 38, 215))
        g.setBrush(glass); g.setPen(QPen(QColor(0, 229, 255, 150), 1)); g.drawRoundedRect(box, 11, 11)
        g.setPen(QPen(QColor(255, 255, 255, 80), 1)); g.drawLine(box.topLeft() + QPointF(10, 1.5), box.topRight() + QPointF(-10, 1.5))
        draw_text(g, box, Qt.AlignCenter, self.badge_text(), font(fonts.UI, 10, QFont.DemiBold), "#00E5FF")

    def hoverEnterEvent(self, e):
        if self.cycle:
            tips.schedule(("Loop Thread", "u:Loop Thread"))

    def hoverLeaveEvent(self, e):
        tips.hide()

TYPES.update({
    "Process Trigger": (G, "process", "Triggers", ["out"], [("name", "Process .exe", "notepad.exe"), ("event", "Fire when it", "Starts", ["Starts", "Exits"])]),
    "Idle Trigger": (G, "idle", "Triggers", ["out"], [("seconds", "Idle, s", 60)]),
    "Mouse Pattern": (B, "spiral", "Mouse", ["out"], [("pattern", "Pattern", "Spiral", ["Spiral", "Grid"])] + XY + [("radius", "Radius, px", 150), ("step", "Step, px", 25), ("delay", "Pause per point, ms", 15)]),
    "Click Color": (B, "colorclick", "Mouse", ["True", "False"], [("region", "Search area", None, "region"), ("color", "Color", "#ff0000"), ("pickc", "From screen", None, "eyedrop"), ("tolerance", "Tolerance", 15), BTN]),
    "Key Spam": (K, "spam", "Keyboard", ["out"], [("key", "Key", "e"), ("cps", "Presses per second", 20), ("duration", "Duration, ms", 2000)]),
    "Wait For Key": (K, "keywait", "Keyboard", ["True", "False"], [("key", "Key", "space"), ("timeout", "Timeout, s (0 = ∞)", 0)]),
    "Switch": (L, "switch", "Logic", ["1", "2", "3"], [("source", "Choose by", "Counter", ["Counter", "Random", "Variable"]), ("var", "Variable", "count")]),
    "Cooldown": (L, "cooldown", "Logic", ["True", "False"], [("seconds", "Once per, s", 5)]),
    "Count Images": (V, "count", "Vision", ["True", "False"], [("image", "Image", "", "image"), ("confidence", "Confidence %", 85), ("region", "Search area", None, "region"), ("var", "Save to variable", "matches"), ("n", "At least N", 1)]),
    "Screenshot": (V, "camera", "Vision", ["out"], [("region", "Search area", None, "region")]),
    "Media Control": (S, "media", "System", ["out"], [("action", "Action", "Play / Pause", ["Play / Pause", "Next Track", "Previous Track", "Volume Up", "Volume Down", "Mute"]), ("times", "Repeat", 1)]),
    "HTTP Request": (S, "http", "System", ["True", "False"], [("method", "Method", "GET", ["GET", "POST"]), ("url", "URL", ""), ("body", "POST body", "")]),
})
PORTS.update({"Click Color": {"True": "Found", "False": "Not Found"}, "Wait For Key": {"True": "Pressed", "False": "Timeout"},
              "Cooldown": {"True": "Pass", "False": "Blocked"}, "Count Images": {"True": ">= N", "False": "< N"},
              "HTTP Request": {"True": "OK", "False": "Failed"}})
