import uuid
from PySide6.QtCore import Qt, Signal, QPointF, QRectF, QLineF, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPathItem
from ui.cursor import cur
from ui.nodes import Node, Link, wire, WORLD
from ui.loop import Capsule
from ui.tooltip import tips

class Canvas(QGraphicsView):
    changed = Signal()
    dropped = Signal(object, str, object)  # нода, сторона, позиция в окне
    settings = Signal(object, object)  # нода, позиция в окне

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(WORLD))
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        self.viewport().setCursor(cur("arrow"))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setMouseTracking(True)
        self.nodes, self.drag, self.pan, self.bottom = {}, None, None, 190
        self.group, self.band, self.capsule, self.phase = None, None, None, 0
        self.timer = QTimer(self, interval=33, timeout=self.tick_anim)
        self.timer.start()
        self.changed.connect(self.mark_rings)

    grid, step = True, 24

    def drawBackground(self, g, rect):
        g.fillRect(rect, QColor("#16181D"))
        g.setPen(QPen(QColor("#3a3e47"), 2))
        if not self.grid:
            return
        step = self.step
        for x in range(int(rect.left() // step) * step, int(rect.right()) + step, step):
            for y in range(int(rect.top() // step) * step, int(rect.bottom()) + step, step):
                g.drawPoint(x, y)

    def load(self, graph):
        self.scene().clear()
        self.nodes, self.drag, self.group, self.band = {}, None, None, None
        for d in graph["nodes"]:
            self._add(d)
        for a, port, b, *sides in graph["links"]:
            self.scene().addItem(Link(self.nodes[a], port, self.nodes[b], *sides[:2], dict(sides[2]) if len(sides) > 2 else None))
        self.mark_rings()
        if self.nodes:
            self.centerOn(self.scene().itemsBoundingRect().center())
            self.keep_inside()

    def mark_rings(self):
        """Все нити замкнутого контура получают ссылку на замыкающую нить."""
        links = self.links()
        rings = []
        for closing in [l for l in links if l.loop]:
            members = [l for l in links if not l.loop and self.reaches(closing.dst, l.src) and self.reaches(l.dst, closing.src)]
            rings.append((len(members), closing, members))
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
        return {"nodes": nodes, "links": links}

    def _add(self, data):
        node = Node(data)
        self.nodes[data["id"]] = node
        self.scene().addItem(node)
        return node

    def spawn(self, kind, params=None, pos=None):
        if pos is None:
            pos = self.mapToScene(self.viewport().rect().center()) - QPointF(95, 40)
            while any((n.pos() - pos).manhattanLength() < 20 for n in self.nodes.values()):
                pos += QPointF(30, 30)
        self._add({"id": uuid.uuid4().hex[:8], "type": kind, "x": pos.x(), "y": pos.y(), "params": params or {}})
        node = list(self.nodes.values())[-1]
        node.setPos(node.clamp(node.pos()))
        self.changed.emit()
        return node

    def remove(self, item):
        if isinstance(item, Node):
            for link in list(dict.fromkeys(item.links)):
                self.remove(link)
            del self.nodes[item.data_["id"]]
        else:
            item.src.links.remove(item); item.dst.links.remove(item)
        self.scene().removeItem(item)
        self.changed.emit()

    def highlight(self, nid):
        for key, node in self.nodes.items():
            node.active = key == nid
            node.update()
        active = self.nodes.get(nid)
        for link in sorted(self.links(), key=lambda l: not l.loop):  # сначала замыкающие
            if link.ring:
                link.hot = link.ring.hot
            elif link.loop:  # нить горит, пока выполняется нода внутри её цикла
                link.hot = bool(active) and self.reaches(link.dst, active) and self.reaches(active, link.src)
            else:
                link.hot = link.dst is active
            link.update()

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
        self.phase += 0.7
        for link in self.links():
            if link.cycle or link.hot:
                link.phase = self.phase * (2 if link.hot else 1)
                link.update()
        self.place_capsule()

    def picked(self):
        return [n for n in self.nodes.values() if n.isSelected()]

    def place_capsule(self):
        nodes = self.picked()
        if len(nodes) < 2 or self.band:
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
        nodes, z = list(origin), self.transform().m11()
        if (pos - start).manhattanLength() < 4 and not moved:
            return
        self.group[2] = True
        r = QRectF()
        for n, p in origin.items():
            r = r.united(QRectF(p.x(), p.y(), n.W, n.H))
        r, s = self.viewportTransform().mapRect(r), self.safe_rect()
        d = pos - start
        dx = max(min(s.left() - r.left(), 0), min(d.x(), max(s.right() - r.right(), 0)))
        dy = max(min(s.top() - r.top(), 0), min(d.y(), max(s.bottom() - r.bottom(), 0)))
        for n in nodes:
            n.setPos(origin[n] + QPointF(dx, dy) / z)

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
        return QRectF(self.viewport().rect()).adjusted(236, 16, -22, -self.bottom)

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

    def keep_inside(self):
        s = self.safe_rect()
        if not self.nodes or s.width() < 300 or s.height() < 200:
            return
        b = self.bounds()
        k = max(min(1, s.width() / b.width(), s.height() / b.height()), 0.45 / self.transform().m11())
        if k < 1:
            self.scale(k, k)
        self.shift()
        for n in self.nodes.values():
            n.setPos(n.clamp(n.pos()))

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
            return
        shift = bool(e.modifiers() & Qt.ShiftModifier)
        if e.button() == Qt.LeftButton:
            item = self.itemAt(pos)
            if isinstance(item, Node) and (shift or not self.port_at(pos) and item.isSelected() and len(self.picked()) > 1):
                self.setFocus()
                was = item.isSelected()
                item.setSelected(True)
                self.group = [pos, {n: n.pos() for n in self.picked()}, False, item, shift, was]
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
        if self.group:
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

    def focusOutEvent(self, e):
        self.cancel_drag()
        super().focusOutEvent(e)

    def keyPressEvent(self, e):
        if self.drag:
            if e.key() == Qt.Key_Escape:
                self.cancel_drag()
        elif e.key() == Qt.Key_Delete:
            for item in sorted(self.scene().selectedItems(), key=lambda i: isinstance(i, Node)):
                self.remove(item)
        else:
            super().keyPressEvent(e)
