import cv2, mss, numpy as np

def grab(region=None):
    with mss.mss() as s:
        m = s.monitors[0]
        if region:
            x, y, w, h = region
            m = {"left": x, "top": y, "width": w, "height": h}
        return np.array(s.grab(m))[:, :, :3], m["left"], m["top"]

def save(path, region):
    cv2.imencode(".png", grab(region)[0])[1].tofile(path)

def find(path, confidence, region=None):
    """Центр найденного шаблона (x, y) или None."""
    tpl = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    img, left, top = grab(region)
    if tpl is None or tpl.shape[0] > img.shape[0] or tpl.shape[1] > img.shape[1]:
        raise ValueError("template is unreadable or larger than the search area")
    _, score, _, loc = cv2.minMaxLoc(cv2.matchTemplate(img, tpl, cv2.TM_CCOEFF_NORMED))
    if score * 100 < confidence:
        return None
    return left + loc[0] + tpl.shape[1] // 2, top + loc[1] + tpl.shape[0] // 2

def find_color(color, tolerance, region=None):
    """Первый (сверху вниз, слева направо) пиксель цвета #rrggbb или None."""
    img, left, top = grab(region)
    want = np.array(list(bytes.fromhex(color.lstrip("#")))[::-1], np.int16)
    hits = np.argwhere(np.abs(img.astype(np.int16) - want).max(axis=2) <= tolerance)
    return (left + int(hits[0][1]), top + int(hits[0][0])) if len(hits) else None

def count(path, confidence, region=None, limit=999):
    """Число непересекающихся совпадений шаблона."""
    tpl = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    img = grab(region)[0]
    if tpl is None or tpl.shape[0] > img.shape[0] or tpl.shape[1] > img.shape[1]:
        raise ValueError("template is unreadable or larger than the search area")
    scores = np.nan_to_num(cv2.matchTemplate(img, tpl, cv2.TM_CCOEFF_NORMED), posinf=0, neginf=0)
    h, w = tpl.shape[:2]
    found = 0
    while found < limit:
        _, score, _, (x, y) = cv2.minMaxLoc(scores)
        if score * 100 < confidence:
            break
        found += 1
        scores[max(0, y - h // 2):y + h // 2 + 1, max(0, x - w // 2):x + w // 2 + 1] = -1
    return found
