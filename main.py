import ctypes, sys, traceback
from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication
from ui import fonts
from ui.overlays import MainWindow, STYLE, ROOT
from ui.tooltip import tips
from ui.modal import Dialog

if sys.platform == "win32":  # своя группа на панели задач, а не значок python.exe
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MacroFlow.App")
app = QApplication(sys.argv)
app.setWindowIcon(QIcon(str(fonts.DIR.parent / "icon.ico")))
failed = fonts.load()
font = QFont(fonts.UI)
font.setPixelSize(13)
font.setStyleStrategy(QFont.PreferAntialias)
font.setHintingPreference(QFont.PreferNoHinting)
app.setFont(font)
app.setStyleSheet(STYLE.replace("@UI", fonts.UI).replace("@MONO", fonts.MONO).replace("@ASSETS", fonts.DIR.parent.as_posix()))
tips.install(app)
w = MainWindow()
w.show()

def report(kind, value, trace):
    """Без консоли ошибки не видны: пишем в error.log и показываем внутри окна."""
    text = "".join(traceback.format_exception(kind, value, trace))
    try:
        with open(ROOT / "error.log", "a", encoding="utf-8") as log:
            log.write(text + "\n")
    except OSError:
        pass
    if sys.__stderr__:
        sys.__stderr__.write(text)
    QTimer.singleShot(0, lambda: Dialog(w, "Error", f"{kind.__name__}: {str(value)[:160]}\nerror.log"))

sys.excepthook = report
if failed:
    Dialog(w, "Fonts", f"Failed to load from {fonts.DIR}:\n" + "\n".join(failed))
sys.exit(app.exec())
