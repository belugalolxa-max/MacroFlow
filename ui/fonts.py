import sys
from pathlib import Path
from PySide6.QtGui import QFontDatabase

UI, MONO = "Segoe UI", "Consolas"
DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "assets" / "fonts"

def load():
    """Регистрирует шрифты и возвращает список незагруженных файлов."""
    global UI, MONO
    failed = []
    for name in ("Montserrat-Regular", "Montserrat-SemiBold", "JetBrainsMono-Regular"):
        fid = QFontDatabase.addApplicationFont(str(DIR / f"{name}.ttf"))
        if fid < 0:
            failed.append(f"{name}.ttf")
        elif name == "Montserrat-Regular":
            UI = QFontDatabase.applicationFontFamilies(fid)[0]
        elif name.startswith("JetBrains"):
            MONO = QFontDatabase.applicationFontFamilies(fid)[0]
    return failed
