"""Физика холста: границы, зазор между нодами, поиск свободного места. Всё в координатах сцены."""
from PySide6.QtCore import QPointF, QRectF

MIN_GAP = 6     # минимальный зазор между карточками
EDGE = 5        # отступ от всех четырёх краёв окна, экранные px
HUD_GAP = 6     # зазор до стеклянных панелей, экранные px
SPOT = 24       # шаг поиска свободного места
JUMP = 80       # курсор ушёл дальше за препятствие в свободное место: нода перескакивает
EPS = 0.01

def union(rects):
    r = QRectF()
    for item in rects:
        r = r.united(item)
    return r

def _near(a0, a1, b0, b1):
    """Интервалы ближе MIN_GAP друг к другу."""
    return a0 < b1 + MIN_GAP - EPS and b0 < a1 + MIN_GAP - EPS

def free(rects, others):
    return not any(_near(a.left(), a.right(), b.left(), b.right()) and _near(a.top(), a.bottom(), b.top(), b.bottom())
                   for a in rects for b in others)

def _fit(d, lo, hi, low, high):
    """Сдвиг по одной оси, при котором отрезок [lo, hi] остаётся в [low, high]."""
    return max(low - lo, min(d, high - hi))

def clamp_delta(rects, d, area):
    r = union(rects)
    return QPointF(_fit(d.x(), r.left(), r.right(), area.left(), area.right()),
                   _fit(d.y(), r.top(), r.bottom(), area.top(), area.bottom()))

def _axis(rects, others, d, horizontal):
    """Наибольший сдвиг по одной оси до первого препятствия (без «туннелирования»)."""
    def span(r, along):
        return (r.left(), r.right()) if along == horizontal else (r.top(), r.bottom())
    for a in rects:
        for b in others:
            if not _near(*span(a, False), *span(b, False)):
                continue
            (a0, a1), (b0, b1) = span(a, True), span(b, True)
            if d > 0 and b0 >= a1 + MIN_GAP - EPS:
                d = min(d, max(0.0, b0 - MIN_GAP - a1))
            elif d < 0 and b1 <= a0 - MIN_GAP + EPS:
                d = max(d, min(0.0, b1 + MIN_GAP - a0))
    return d

def slide(rects, others, d, area):
    """Сдвиг группы единым блоком: упирается в ноды и края, скользит вдоль граней."""
    d = clamp_delta(rects, d, area)
    results = []
    for first in (True, False):  # X→Y и Y→X: берём то, что ближе к курсору
        moved, total = rects, [0.0, 0.0]
        for horizontal in (first, not first):
            step = _axis(moved, others, d.x() if horizontal else d.y(), horizontal)
            shift = QPointF(step, 0) if horizontal else QPointF(0, step)
            moved = [r.translated(shift) for r in moved]
            total[0 if horizontal else 1] = step
        results.append(QPointF(*total))
    best = min(results, key=lambda r: (r - d).manhattanLength())
    if (best - d).manhattanLength() > JUMP and free([r.translated(d) for r in rects], others):
        return d
    return best

def nearest(rect, others, area):
    """Ближайший сдвиг одной карточки вплотную к краям препятствий. None: не нашлось."""
    base = clamp_delta([rect], QPointF(), area)
    xs, ys = {base.x()}, {base.y()}
    for b in others:
        xs |= {b.left() - MIN_GAP - rect.right(), b.right() + MIN_GAP - rect.left()}
        ys |= {b.top() - MIN_GAP - rect.bottom(), b.bottom() + MIN_GAP - rect.top()}
    spots = {(d.x(), d.y()) for d in (clamp_delta([rect], QPointF(x, y), area) for x in xs for y in ys)}
    for x, y in sorted(spots, key=lambda s: (s[0] ** 2 + s[1] ** 2, -s[1], -s[0])):
        if free([rect.translated(x, y)], others):
            return QPointF(x, y)
    return None

def find_offset(rects, others, area=None):
    """Ближайший по спирали сдвиг, при котором группа ни с кем не пересекается. None: места нет.
    area=None: без границ."""
    base = clamp_delta(rects, QPointF(), area) if area else QPointF()
    if area:
        r = union(rects)
        if r.width() > area.width() + EPS or r.height() > area.height() + EPS:
            return None
        rings = int(max(area.width(), area.height()) // SPOT) + 2
    else:
        rings = 400
    for k in range(rings + 1):
        side = range(-k, k + 1)
        ring = {c for i in side for c in ((i, -k), (i, k), (-k, i), (k, i))}
        for i, j in sorted(ring, key=lambda c: (c[0] ** 2 + c[1] ** 2, -c[1], -c[0])):  # сначала вниз и вправо
            d = base + QPointF(i, j) * SPOT
            if area:
                d = clamp_delta(rects, d, area)
            if free([r.translated(d) for r in rects], others):
                return d
    return None
