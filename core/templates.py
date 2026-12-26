"""Шаблоны новых макросов: JSON из macros/templates."""
import json, shutil
from core.hotkeys import clean

# id, значок, название, описание ({key}: назначенная клавиша), клавиша по замыслу
TEMPLATES = (
    ("empty", "plus", "Empty Canvas", "A blank sheet to build from scratch.", None),
    ("autoclicker", "click", "Smart Auto-Clicker", "{key} → click ±5 px → 80–150 ms ↻", "F6"),
    ("vision", "image", "Vision Image Bot", "{key} → find image → click or wait ↻", "F7"),
    ("conditional", "drop", "Conditional Loop", "{key} → color → key → counter ↻", "F8"),
)
SPARE = ("F6", "F7", "F8", "F10", "F2", "F3", "F4", "F5", "F1")

def used_keys(macros, cfg):
    used = {clean(cfg.get("stop")), clean(cfg.get("record"))}
    for f in macros.glob("*.json"):
        try:
            nodes = json.loads(f.read_text("utf-8"))["nodes"]
        except (OSError, ValueError, KeyError):
            continue  # битый файл не должен мешать созданию
        used |= {clean(n["params"].get("hotkey", "F6")) for n in nodes if n["type"] == "Trigger"}
    return used

def free_key(preferred, used):
    """Клавиша по замыслу, а если занята, то первая свободная; "" если свободных нет."""
    return next((k for k in (preferred, *SPARE) if clean(k) not in used), "")

def build(kind, folder, images, key):
    if kind == "empty":
        return {"nodes": [], "links": []}
    graph = json.loads((folder / f"{kind}.json").read_text("utf-8"))
    for node in graph["nodes"]:
        p = node["params"]
        if node["type"] == "Trigger":
            p["hotkey"] = key
        if p.get("image"):  # образец копируется к картинкам пользователя
            target = images / p["image"]
            if not target.exists():
                shutil.copy(folder / p["image"], target)
            p["image"] = f"images/{p['image']}"
    return graph
