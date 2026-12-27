"""Шаблоны новых макросов: JSON из macros/templates."""
import json, shutil
from core.hotkeys import clean

# id, значок, название, описание ({key}: назначенная клавиша), клавиша по замыслу
TEMPLATES = (
    ("empty", "plus", "Empty Canvas", "A blank sheet to build from scratch.", None),
    ("autoclicker", "click", "Smart Auto-Clicker", "{key} → click ±5 px → 80–150 ms ↻", "F6"),
    ("vision", "image", "Vision Image Bot", "{key} → find image → click or wait ↻", "F7"),
    ("conditional", "drop", "Conditional Loop", "{key} → color → key → counter ↻", "F8"),
    ("rapidfire", "spam", "Rapid Fire (Key Spam)", "Hold {key} → E at 15 CPS ↻", "F6"),
    ("bezier", "move", "Bezier Smart Clicker", "{key} → curved move → click ±6 px ↻", "F7"),
    ("autoloot", "spiral", "Auto-Loot Spiral Search", "{key} → spiral → click by color ↻", "F9"),
    ("ocr", "ocr", "OCR Text Watcher", "{key} → find text → click and beep ↻", "F10"),
    ("antiafk", "random", "Anti-AFK Movement", "{key} → random W A S D → wait 15–30 s ↻", "F2"),
    ("potion", "drop", "Auto Potion by Pixel", "Run → low bar color → key 1, every 3 s", None),
    ("monitor", "http", "Screen Monitor + Webhook", "{key} → wait image → screenshot → alert", "F3"),
    ("window", "window", "Window Auto-Focus Macro", "Run → window appears → click → type", None),
    ("farm", "click", "3-Point Farm Route", "{key} → point 1 → 2 → 3 ↻", "F4"),
    ("sorter", "drag", "Inventory Drag Sorter", "{key} → drag A to B, 10 times", "F5"),
)
CATEGORIES = ("All", "Gaming", "Vision", "Utility")
CATEGORY = {"autoclicker": "Gaming", "rapidfire": "Gaming", "bezier": "Gaming", "autoloot": "Gaming", "antiafk": "Gaming",
            "potion": "Gaming", "farm": "Gaming", "sorter": "Gaming", "vision": "Vision", "conditional": "Vision", "ocr": "Vision",
            "monitor": "Vision", "empty": "Utility", "window": "Utility"}
# F8 — клавиша остановки, F11 — полный экран; если все F заняты, идут сочетания с Ctrl
SPARE = ("F6", "F7", "F9", "F10", "F2", "F3", "F4", "F5", "F1", "F12", *(f"Ctrl+F{i}" for i in (6, 7, 9, 10, 2, 3, 4, 5, 1, 12)))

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
