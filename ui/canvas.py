import copy, json, time, uuid
from functools import wraps
from PySide6.QtCore import Qt, Signal, QPoint, QPointF, QRectF, QLineF, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QLinearGradient, QPolygon, QOpenGLContext, QSurfaceFormat
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPathItem
from ui.cursor import cur
from ui.chrome import TOP
from ui.nodes import Node, Link, wire, WORLD
from ui.loop import Capsule, FLOW, loop_speed
from ui.tooltip import tips
from ui import physics

HISTORY = 40

def batched(fn):
    """Составное действие целиком становится одним шагом Ctrl+Z."""
    @wraps(fn)
    def run(self, *args, **kwargs):
        self.batching += 1
        try:
            return fn(self, *args, **kwargs)
        finally:
            self.batching -= 1
            self.commit()
    return run

class Canvas(QGraphicsView):
    changed = Signal()
    dropped = Signal(object, str, object)  # нода, сторона, позиция в окне
    settings = Signal(object, object)  # нода, позиция в окне

    def __init__(self, opengl=False):
        super().__init__()
        self.gl = opengl and self.use_opengl()
        self.target = None  # целевое окно макроса; None: весь экран
        self.dots = (None, None)
        self.undo, self.redo, self.current, self.merged, self.batching = [], [], None, (None, 0), 0
        self.rpress, self.marquee = None, None
        self.setScene(QGraphicsScene(WORLD))
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        self.viewport().setCursor(cur("arrow"))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        # QOpenGLWidget не умеет частичную перерисовку, поэтому с ним только Full
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate if self.gl else QGraphicsView.MinimalViewportUpdate)
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setMouseTracking(True)
        self.nodes, self.drag, self.pan, self.bottom = {}, None, None, 190
        self.group, self.band, self.capsule = None, None, None
        self.timer = QTimer(self, interval=33, timeout=self.tick_anim)
        self.timer.start()
        self.changed.connect(self.mark_rings)

    grid, step = True, 24
    hud = staticmethod(lambda: [])  # экранные прямоугольники панелей; задаёт главное окно

    def use_opengl(self):
        """GPU-viewport; если OpenGL недоступен, остаётся обычный QWidget."""
        try:
            from PySide6.QtOpenGLWidgets import QOpenGLWidget
            if not QOpenGLContext().create():
                return False
            view, fmt = QOpenGLWidget(), QSurfaceFormat()
            fmt.setSamples(4)
            view.setFormat(fmt)
            self.setViewport(view)
            return True
        except Exception:
            return False

    def drawBackground(self, g, rect):
        g.fillRect(rect, QColor("#16181D"))
        g.setPen(QPen(QColor("#3a3e47"), 2))
        if not self.grid:
            return
        step = self.step
        x0, y0 = int(rect.left() // step) * step, int(rect.top() // step) * step
        size = (step, int(rect.right() - x0) // step + 2, int(rect.bottom() - y0) // step + 2)
        if self.dots[0] != size:  # массив точек строится один раз на размер, дальше только сдвигается
            self.dots = (size, QPolygon([QPoint(i * step, j * step) for i in range(size[1]) for j in range(size[2])]))
        g.translate(x0, y0)
        g.drawPoints(self.dots[1])
        g.translate(-x0, -y0)

    def snapshot(self):
        graph = self.dump()
        graph["links"].sort(key=json.dumps)  # порядок нитей в сцене не считается изменением
        return json.dumps(graph, ensure_ascii=False)

    def reset_history(self):
        self.undo, self.redo, self.current, self.merged = [], [], self.snapshot(), (None, 0)

    def commit(self, merge=None):
        """Если граф изменился, прежнее состояние уходит в стек. merge: ключ для склейки набора текста."""
        if self.batching or self.current is None:
            return
        state = self.snapshot()
        if state == self.current:
            return
        now = time.monotonic()
        if not (merge and merge == self.merged[0] and now - self.merged[1] < 1.0):
            self.undo = [*self.undo, self.current][-HISTORY:]
        self.redo, self.current, self.merged = [], state, (merge, now)

    def travel(self, redo=False):
        """Шаг по истории без сброса панорамы и зума."""
        source, target = (self.redo, self.undo) if redo else (self.undo, self.redo)
        if not source:
            return False
        target.append(self.current)
        self.current, self.merged = source.pop(), (None, 0)
        bars = self.horizontalScrollBar(), self.verticalScrollBar()
        at = [bar.value() for bar in bars]
        selected = [n.data_["id"] for n in self.picked()]
        self.load(json.loads(self.current), center=False)
        for bar, value in zip(bars, at):
            bar.setValue(value)
        for key in selected:
            if key in self.nodes:
                self.nodes[key].setSelected(True)
        self.viewport().update()
        return True

    def load(self, graph, center=True):
        self.cancel_marquee()
        self.target = graph.get("target_window")
        self.scene().clear()
        self.nodes, self.drag, self.group, self.band = {}, None, None, None
        for d in graph["nodes"]:
            self._add(d)
        if center:  # не при Ctrl+Z / Ctrl+Y: история восстанавливается как была
            self.separate()
        for a, port, b, *sides in graph["links"]:
            self.scene().addItem(Link(self.nodes[a], port, self.nodes[b], *sides[:2], dict(sides[2]) if len(sides) > 2 else None))
        self.mark_rings()
        if center and self.nodes:
            self.centerOn(self.scene().itemsBoundingRect().center())
            self.keep_inside()

    def get_exact_canvas_bounds(self):
        """Всё видимое окно до самых краёв, в координатах сцены."""
        e = physics.EDGE
        r = QRectF(self.viewport().rect()).adjusted(e, e, -e, -e)
        return self.viewportTransform().inverted()[0].mapRect(r)

    def hud_zones(self):
        """Запретные зоны панелей в координатах сцены, с учётом текущих панорамы и зума."""
        inverse = self.viewportTransform().inverted()[0]
        pad = physics.HUD_GAP / self.transform().m11() - physics.MIN_GAP  # на экране всегда HUD_GAP px
        return [inverse.mapRect(QRectF(r)).adjusted(-pad, -pad, pad, pad) for r in self.hud()]

    def obstacles(self, skip=()):
        skip = set(skip)
        return [n.card() for n in self.nodes.values() if n not in skip] + self.hud_zones()

    def eject(self, rects, skip=()):
        """Сдвиг до ближайшего свободного места в окне; за краем — только если окно заполнено."""
        others = self.obstacles(skip)
        if physics.free(rects, others):
            return QPointF()
        area = self.get_exact_canvas_bounds()
        d = physics.nearest(rects[0], others, area) if len(rects) == 1 else None
        for where in (area, None):
            if d is None:
                d = physics.find_offset(rects, others, where)
        return d if d is not None else QPointF()

    def node_at(self, pos):
        return isinstance(self.itemAt(pos), Node)

    def resolve_node_collision(self, origin, delta):
        """origin: {нода: позиция в начале}. Двигает группу к цели, не ломая расстояний."""
        nodes = list(origin)
        rects = [n.card() for n in nodes]
        if not physics.free(rects, self.hud_zones()):  # после панорамы ноды оказались под панелью
            out = self.eject(rects, nodes)
            for n in nodes:
                n.setPos(n.pos() + out)
        lead = nodes[0]
        step = origin[lead] + delta - lead.pos()
        d = physics.slide([n.card() for n in nodes], self.obstacles(nodes), step, self.get_exact_canvas_bounds())
        for n in nodes:
            n.setPos(n.pos() + d)

    def place_node(self, node, pos):
        node.setPos(node.clamp(pos))
        node.setPos(node.pos() + self.eject([node.card()], [node]))

    def separate(self):
        """Разводит наложенные ноды из старых или чужих файлов."""
        placed = []
        for n in self.nodes.values():
            if not physics.free([n.card()], placed):
                d = physics.find_offset([n.card()], placed)
                if d is not None:
                    n.setPos(n.pos() + d)
            placed.append(n.card())

    def pull_inside(self):
        """Выталкивает ноды из-под панелей и из-за краёв окна, если для них есть место."""
        area, zones = self.get_exact_canvas_bounds(), self.hud_zones()
        for n in self.nodes.values():
            if not area.adjusted(-0.5, -0.5, 0.5, 0.5).contains(n.card()) or not physics.free([n.card()], zones):
                d = physics.nearest(n.card(), self.obstacles([n]), area)
                if d is not None:
                    n.setPos(n.pos() + d)

    def settle(self):
        """Панели изменили размер: поправка не является действием пользователя."""
        if self.idle:
            self.pull_inside()
            if self.current is not None and not self.batching:
                self.current = self.snapshot()

    def mark_rings(self):
        """Все нити замкнутого контура получают ссылку на замыкающую нить."""
        links = self.links()
        rings = []
        for closing in [l for l in links if l.loop]:
            members = [l for l in links if not l.loop and self.reaches(closing.dst, l.src) and self.reaches(l.dst, closing.src)]
            rings.append((len(members), closing, members))
            inside = {closing.src, closing.dst, *(n for l in members for n in (l.src, l.dst))}
            closing.waits = [n for n in inside if n.data_["type"] == "Delay"]
        for link in links:
            link.prepareGeometryChange()
            link.ring = None
        for _, closing, members in sorted(rings, key=lambda r: r[0]):  # общая нить берёт меньшее кольцо
            for link in members:
                link.ring = link.ring or closing
        for link in links:
            link.update()

    def dump(self):
        nodes = [{**n.data_, "x": n.x(), "y": n.y()} for n in self.nodes.values()]
        links = [[l.src.data_["id"], l.port, l.dst.data_["id"], l.ss, l.ds, *([dict(l.loop)] if l.loop else [])] for l in self.scene().items() if isinstance(l, Link)]
        return {"nodes": nodes, "links": links, **({"target_window": self.target} if self.target else {})}

    def _add(self, data):
        node = Node(data)
        self.nodes[data["id"]] = node
        self.scene().addItem(node)
        return node

    def spawn(self, kind, params=None, pos=None):
        auto = pos is None
        if auto:
            pos = self.mapToScene(self.viewport().rect().center())
        node = self._add({"id": uuid.uuid4().hex[:8], "type": kind, "x": pos.x(), "y": pos.y(), "params": params or {}})
        if auto:
            pos = pos - QPointF(node.W / 2, node.H / 2)
        self.place_node(node, pos)
        self.reveal([node])
        self.changed.emit()
        return node

    @batched
    def remove(self, item):
        if isinstance(item, Node):
            for link in list(dict.fromkeys(item.links)):
                self.remove(link)
            del self.nodes[item.data_["id"]]
        else:
            item.src.links.remove(item); item.dst.links.remove(item)
        self.scene().removeItem(item)
        self.changed.emit()

    def highlight(self, nid, instant=False):
        for key, node in self.nodes.items():
            node.active = key == nid
            if node.active:
                node.glow = 1.0
            elif instant:
                node.glow = 0.0
            node.update()
        if not getattr(self, "fader", None):
            self.fader = QTimer(self, interval=16, timeout=self.fade_glow)
        if not self.fader.isActive():
            self.faded_at = time.monotonic()
            self.fader.start()
        active = self.nodes.get(nid)
        for link in sorted(self.links(), key=lambda l: not l.loop):  # сначала замыкающие
            if link.ring:
                link.hot = link.ring.hot
            elif link.loop:  # нить горит, пока выполняется нода внутри её цикла
                link.hot = bool(active) and self.reaches(link.dst, active) and self.reaches(active, link.src)
            else:
                link.hot = link.dst is active
            link.update()

    def fade_glow(self):
        now = time.monotonic()
        step, self.faded_at = (now - self.faded_at) / 0.2, now  # гаснет за 200 мс
        busy = False
        for node in self.nodes.values():
            if node.glow and not node.active:
                node.glow = max(0.0, node.glow - step)
                node.update()
                busy = busy or node.glow > 0
        if not busy:
            self.fader.stop()

    def links(self):
        return [i for i in self.scene().items() if isinstance(i, Link)]

    def ring(self, src, dst, ds):
        """Замыкание кольца в сам триггер: он становится точкой входа на новый круг."""
        return src is not dst and dst.data_["type"].endswith("Trigger") and ds in dst.pins() and self.reaches(dst, src)

    def reaches(self, a, b):
        seen, todo = set(), [a]
        while todo:
            node = todo.pop()
            if node is b:
                return True
            if node not in seen:
                seen.add(node)
                todo += [l.dst for l in node.links if l.src is node and not l.loop]
        return False

    def tick_anim(self):
        self.place_capsule()
        window = self.window()
        if not self.isVisible() or window.isMinimized() or not self.isEnabled():  # свёрнуто или открыто модальное окно
            return
        links = self.links()
        if not window.isActiveWindow() and not any(l.hot for l in links):
            return  # в фоне без работающего макроса не тратим GPU
        dt = self.timer.interval() / 1000
        for ring in (l for l in links if l.loop):  # задержки читаются заново: правка в попапе видна сразу
            delay = ring.loop["delay"] + sum((n.data_["params"]["min"] + n.data_["params"]["max"]) / 2 for n in ring.waits)
            ring.phase += loop_speed(delay) * dt
        seen = self.mapToScene(self.viewport().rect()).boundingRect()
        for link in links:
            if link.ring:
                link.phase = link.ring.phase  # всё кольцо движется как одна лента
            elif not link.loop:
                link.phase += FLOW * (2 if link.hot else 1) * dt
            if link.sceneBoundingRect().intersects(seen):
                link.animate()

    def picked(self):
        return [n for n in self.nodes.values() if n.isSelected()]

    def place_capsule(self):
        nodes = self.picked()
        if len(nodes) < 2 or self.band or self.marquee:
            if self.capsule:
                self.capsule.hide()
            return
        if not self.capsule:
            self.capsule = Capsule(self)
        r = QRectF()
        for n in nodes:
            r = r.united(n.card())
        r, c, s = self.viewportTransform().mapRect(r), self.capsule, self.safe_rect()
        if not c.isVisible():
            c.retranslate(); c.show(); c.raise_()
        x = max(s.left(), min(r.center().x() - c.width() / 2, s.right() - c.width()))
        y = r.top() - c.height() - 14
        if y < s.top():
            y = min(r.bottom() + 14, s.bottom() - c.height())
        c.move(round(x), round(y))

    @batched
    def chain(self, loop):
        nodes = [n for n in self.picked() if n.pins()]
        if len(nodes) < 2:
            return
        xs, ys = [n.x() for n in nodes], [n.y() for n in nodes]
        flat = max(xs) - min(xs) >= max(ys) - min(ys)
        # триггеры в начале, ноды без выходов в конце
        nodes.sort(key=lambda n: (not n.data_["type"].endswith("Trigger"), not n.outputs(), *((n.x(), n.y()) if flat else (n.y(), n.x()))))
        for link in self.links():
            if link.src in nodes and link.dst in nodes:
                self.remove(link)
        def join(a, b, ds, ss=None):
            outs = a.outputs()
            if not outs or not (b.can_in(ds) or self.ring(a, b, ds)):
                return
            port = "Done" if "Done" in outs else outs[0]
            side = ss if ss and len(outs) == 1 else a.side_of(port)
            for old in [l for l in a.links if l.src is a and l.port == port]:
                self.remove(old)
            back = a is b or self.reaches(b, a)
            self.scene().addItem(Link(a, port, b, side, ds, {"mode": "inf", "count": 3, "delay": 50} if back else None))
        for a, b in zip(nodes, nodes[1:]):
            d = b.pos() - a.pos()
            if abs(d.x()) >= abs(d.y()):
                join(a, b, "L" if d.x() >= 0 else "R", "R" if d.x() >= 0 else "L")
            else:
                join(a, b, "T" if d.y() >= 0 else "B", "B" if d.y() >= 0 else "T")
        first = nodes[0]
        if loop and first is not nodes[-1]:
            join(nodes[-1], first, "B" if flat else "R", "B" if flat else "R")
        self.changed.emit()

    def drag_group(self, pos):
        start, origin, moved = self.group[:3]
        if (pos - start).manhattanLength() < 4 and not moved:
            return
        self.group[2] = True
        self.resolve_node_collision(origin, QPointF(pos - start) / self.transform().m11())

    def port_at(self, pos):
        """Ближайший к курсору пин в радиусе 12 экранных px (не меньше самого кружка)."""
        p, best = self.mapToScene(pos), None
        limit = max(12 / self.transform().m11(), 8)
        for node in self.nodes.values():
            for name in node.pins():
                dist = QLineF(node.mapToScene(node.anchor(name)), p).length()
                if dist <= limit:
                    best, limit = (node, name), dist
        return best

    def cancel_drag(self):
        if self.drag:
            self.scene().removeItem(self.drag[2])
            self.drag = None

    def safe_rect(self):
        return QRectF(self.viewport().rect()).adjusted(236, TOP + 16, -22, -self.bottom)

    def bounds(self):
        r = QRectF()
        for n in self.nodes.values():
            r = r.united(n.mapRectToScene(QRectF(0, 0, n.W, n.H)))
        return self.viewportTransform().mapRect(r)

    def scroll_by(self, dx, dy):
        for bar, v in ((self.horizontalScrollBar(), dx), (self.verticalScrollBar(), dy)):
            bar.setValue(bar.value() - round(v))

    def shift(self):
        b, s = self.bounds(), self.safe_rect()
        dx = s.left() - b.left() if b.left() < s.left() else min(0, s.right() - b.right())
        dy = s.top() - b.top() if b.top() < s.top() else min(0, s.bottom() - b.bottom())
        self.scroll_by(dx, dy)

    def fit_view(self):
        """Зум и панорама, при которых вся схема видна. Ноды не двигает."""
        s, b = self.safe_rect(), self.bounds()
        if not self.nodes or s.width() < 300 or s.height() < 200:
            return
        k = max(min(1, s.width() / b.width(), s.height() / b.height()), 0.45 / self.transform().m11())
        if k < 1:
            self.scale(k, k)
        self.shift()

    def reveal(self, nodes):
        """Свободного места в окне не нашлось: отдаляем вид, а не накладываем ноды."""
        area = self.get_exact_canvas_bounds().adjusted(-0.5, -0.5, 0.5, 0.5)
        if not all(area.contains(n.card()) for n in nodes):
            self.fit_view()

    def keep_inside(self):
        s = self.safe_rect()
        if not self.nodes or s.width() < 300 or s.height() < 200:
            return
        b = self.bounds()
        self.fit_view()
        self.pull_inside()
        if self.current is not None:  # подгонка под окно не является действием пользователя
            self.current = self.snapshot()

    @batched
    def connect_pins(self, a, sa, b, sb):
        """Связывает два пина; направление выбирается по тому, где выход и вход."""
        for src, ss, dst, ds in ((a, sa, b, sb), (b, sb, a, sa)):
            port = src.can_out(ss)
            if port and (dst.can_in(ds) or self.ring(src, dst, ds)):
                for old in [l for l in src.links if l.src is src and l.port == port]:
                    self.remove(old)
                back = src is dst or self.reaches(dst, src)
                self.scene().addItem(Link(src, port, dst, ss, ds, {"mode": "inf", "count": 3, "delay": 50} if back else None))
                self.changed.emit()
                return

    def wheelEvent(self, e):
        f = 1.15 if e.angleDelta().y() > 0 else 1 / 1.15
        old = self.transform().m11()
        new = max(0.45, min(old * f, 1.6))
        self.scale(new / old, new / old)

    def mousePressEvent(self, e):
        pos = e.position().toPoint()
        if self.drag:  # любая другая кнопка отменяет нить
            self.cancel_drag()
            return
        if e.button() == Qt.MiddleButton:
            self.pan = pos
            return
        if e.button() in (Qt.LeftButton, Qt.RightButton):
            item = self.itemAt(pos)
            if isinstance(item, Link) and item.cycle and (item.badge().contains(self.mapToScene(pos)) or not self.port_at(pos)):
                tips.hide()
                self.settings.emit(item if item.loop else item.ring, pos)
                return
        if e.button() == Qt.RightButton:
            item = self.itemAt(pos)
            if isinstance(item, Node):
                self.settings.emit(item, pos)
            elif isinstance(item, Link):
                self.remove(item)
            else:  # пустое место: при сдвиге начнётся рамка
                self.rpress = (pos, bool(e.modifiers() & Qt.ShiftModifier))
                self.setFocus()
            return
        shift = bool(e.modifiers() & Qt.ShiftModifier)
        if e.button() == Qt.LeftButton:
            item = self.itemAt(pos)
            add = shift or bool(e.modifiers() & Qt.ControlModifier)
            if isinstance(item, Node) and (shift or not self.port_at(pos)):  # все ноды тащит одна физика
                self.setFocus()
                was = item.isSelected()
                if not was and not add:
                    self.scene().clearSelection()
                item.setSelected(True)
                grabbed = {item: item.pos(), **{n: n.pos() for n in self.picked()}}
                self.group = [pos, grabbed, False, item, add, was]
                return
            if shift and item is None:
                self.setFocus()
                band = self.scene().addRect(QRectF(), QPen(QColor("#00E5FF"), 0, Qt.DashLine), QColor(0, 229, 255, 30))
                self.band = (self.mapToScene(pos), band, self.picked())
                return
        hit = self.port_at(pos)
        if hit and e.button() == Qt.LeftButton:
            temp = QGraphicsPathItem()
            temp.setPen(QPen(QColor("#aab"), 2, Qt.DashLine))
            self.scene().addItem(temp)
            self.drag = (*hit, temp)
            self.setFocus()
            return
        if e.button() == Qt.LeftButton and self.itemAt(pos) is None:
            self.scene().clearSelection()
            self.setFocus()
            self.pan = pos
            self.viewport().setCursor(cur("grab"))
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        pos = e.position().toPoint()
        if self.rpress:
            self.drag_marquee(pos, e.buttons())
        elif self.group:
            self.drag_group(pos)
        elif self.band:
            origin, item, before = self.band
            area = QRectF(origin, self.mapToScene(pos)).normalized()
            item.setRect(area)
            for n in self.nodes.values():
                n.setSelected(n in before or area.intersects(n.card()))
        elif self.pan is not None:
            d, self.pan = pos - self.pan, pos
            dx, dy = d.x(), d.y()
            self.scroll_by(dx, dy)
        elif self.drag and not e.buttons() & Qt.LeftButton:  # отпускание потерялось
            self.cancel_drag()
        elif self.drag:
            node, name, temp = self.drag
            a, b, hit = node.mapToScene(node.anchor(name)), self.mapToScene(pos), self.port_at(pos)
            if hit and (hit[0] is not node or hit[1] != name):
                b, side = hit[0].mapToScene(hit[0].anchor(hit[1])), hit[1]
            else:
                d = b - a
                side = ("L" if d.x() > 0 else "R") if abs(d.x()) > abs(d.y()) else ("T" if d.y() > 0 else "B")
            target = hit[0].card() if hit and hit[0] is not node else None
            temp.setPath(wire(a, name, b, side, node.card(), target))
        else:
            if not e.buttons():
                self.viewport().setCursor(cur("cross" if self.port_at(pos) else "arrow"))
            super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.RightButton and not self.drag:
            self.cancel_marquee()
            return
        if self.group:
            _, _, moved, item, shift, was = self.group
            self.group = None
            if moved:
                self.changed.emit()
            elif shift and was:
                item.setSelected(False)
            elif not shift:
                self.scene().clearSelection(); item.setSelected(True)
        elif self.band:
            self.scene().removeItem(self.band[1])
            self.band = None
        elif self.pan is not None:
            self.pan = None
            self.viewport().setCursor(cur("arrow"))
        elif self.drag:
            if e.button() != Qt.LeftButton:
                return
            node, name, _ = self.drag
            self.cancel_drag()
            pos = e.position().toPoint()
            if self.childAt(pos) is not self.viewport():  # над панелью или вне холста
                return
            hit = self.port_at(pos)
            if hit and (hit[0] is not node or hit[1] != name):
                self.connect_pins(node, name, *hit)
            elif not hit and not isinstance(self.itemAt(pos), Node):
                self.dropped.emit(node, name, pos)
        else:
            super().mouseReleaseEvent(e)
            self.changed.emit()

    def mouseDoubleClickEvent(self, e):
        if self.itemAt(e.position().toPoint()) is None:
            self.keep_inside()  # вернуть ноды в видимую область
        else:
            super().mouseDoubleClickEvent(e)

    def drag_marquee(self, pos, buttons):
        origin, add = self.rpress
        if not buttons & Qt.RightButton:  # отпускание потерялось
            return self.cancel_marquee()
        if not self.marquee:
            if (pos - origin).manhattanLength() <= 5:
                return
            before = set(self.picked()) if add else set()
            self.marquee = [self.mapToScene(origin), before, QRectF()]
            self.viewport().setCursor(cur("cross"))
        start, before, old = self.marquee
        area = QRectF(start, self.mapToScene(pos)).normalized()
        box = QRectF(self.mapFromScene(start), QPointF(pos)).normalized()
        self.marquee[2] = box
        for n in self.nodes.values():
            n.setSelected(n in before or area.intersects(n.card()))
        self.viewport().update(old.united(box).adjusted(-6, -6, 6, 6).toAlignedRect())

    def cancel_marquee(self):
        if self.marquee:
            self.viewport().update(self.marquee[2].adjusted(-6, -6, 6, 6).toAlignedRect())
            self.viewport().setCursor(cur("arrow"))
        self.rpress, self.marquee = None, None

    def drawForeground(self, g, rect):
        if not self.marquee:
            return
        box = self.marquee[2]
        g.save()
        g.resetTransform()  # рамка в экранных пикселях: скругление не зависит от зума
        g.setRenderHint(QPainter.Antialiasing)
        g.setPen(QPen(QColor(59, 130, 246, 50), 4))
        g.setBrush(QColor(41, 121, 255, 28))
        g.drawRoundedRect(box, 10, 10)
        shine = QLinearGradient(box.topLeft(), box.topLeft() + QPointF(0, min(box.height(), 48)))
        shine.setColorAt(0, QColor(255, 255, 255, 28)); shine.setColorAt(1, QColor(255, 255, 255, 0))
        g.setPen(QPen(QColor(59, 130, 246, 180), 1.5))
        g.setBrush(shine)
        g.drawRoundedRect(box, 10, 10)
        g.restore()

    def focusOutEvent(self, e):
        self.cancel_drag()
        self.cancel_marquee()
        super().focusOutEvent(e)

    def duplicate(self, offset=35):
        """Ctrl+D: независимые копии выделенных нод вместе со связями между ними."""
        nodes = self.picked()
        if not nodes:
            return
        r = QRectF()
        for n in nodes:
            r = r.united(QRectF(n.x(), n.y(), n.W, n.H))
        area = self.get_exact_canvas_bounds()

        def step(lo, hi, low, high):  # у края копия уходит в другую сторону
            return -offset if hi + offset > high and lo - offset >= low else offset

        shift = QPointF(step(r.left(), r.right(), area.left(), area.right()), step(r.top(), r.bottom(), area.top(), area.bottom()))
        rects = [n.card().translated(shift) for n in nodes]
        shift += self.eject(rects)  # вся группа ищет место единым блоком
        links = [l for l in reversed(self.links()) if l.src in nodes and l.dst in nodes]
        self.scene().clearSelection()
        clones = {}
        for n in nodes:
            pos = n.pos() + shift
            data = copy.deepcopy(n.data_)
            data.update(id=uuid.uuid4().hex[:8], x=pos.x(), y=pos.y())
            clones[n] = self._add(data)
            clones[n].setSelected(True)
        for l in links:
            self.scene().addItem(Link(clones[l.src], l.port, clones[l.dst], l.ss, l.ds, copy.deepcopy(l.loop)))
        self.reveal(clones.values())
        self.changed.emit()

    @property
    def idle(self):
        """Мышь не занята: ни нить, ни перетаскивание, ни рамка, ни панорама."""
        return not (self.drag or self.group or self.band or self.marquee or self.rpress or self.pan is not None)

    def select_all(self):
        """Ctrl+A: все ноды холста."""
        self.scene().clearSelection()
        for node in self.nodes.values():
            node.setSelected(True)
        self.setFocus()
        self.place_capsule()

    @batched
    def remove_selected(self):
        """Один шаг Ctrl+Z, одна запись файла и один пересчёт колец на всю пачку."""
        items = sorted(self.scene().selectedItems(), key=lambda i: isinstance(i, Node))
        if not items:
            return
        blocked = self.blockSignals(True)
        try:
            for item in items:
                self.remove(item)
        finally:
            self.blockSignals(blocked)
        self.changed.emit()
        self.place_capsule()

    def keyPressEvent(self, e):
        # hasFocus: не срабатывает из полей ввода; виртуальный код 0x44 работает и в русской раскладке
        if (e.modifiers() == Qt.ControlModifier and (e.key() == Qt.Key_D or e.nativeVirtualKey() == 0x44)
                and self.hasFocus() and not (self.drag or self.group or self.band or self.marquee)):
            if not e.isAutoRepeat():
                self.duplicate()
        elif self.drag:
            if e.key() == Qt.Key_Escape:
                self.cancel_drag()
        else:
            super().keyPressEvent(e)
