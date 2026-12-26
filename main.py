import ctypes, os, sys, traceback
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor, QFont, QIcon, QPalette
from PySide6.QtWidgets import QApplication
from ui import fonts
from ui.overlays import MainWindow, STYLE, ROOT
from ui.tooltip import tips
from ui.modal import Dialog
from ui.i18n import T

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
palette = QPalette()  # без неё Qt заливает фон системным светло-серым
for role, color in ((QPalette.Window, "#16181D"), (QPalette.Base, "#16181D"), (QPalette.AlternateBase, "#1B1E26"),
                    (QPalette.Button, "#22252D"), (QPalette.WindowText, "#F2F4F8"), (QPalette.Text, "#F2F4F8"),
                    (QPalette.ButtonText, "#F2F4F8"), (QPalette.PlaceholderText, "#7C8495"),
                    (QPalette.Highlight, "#2563EB"), (QPalette.HighlightedText, "#FFFFFF")):
    palette.setColor(role, QColor(color))
app.setPalette(palette)
app.setStyleSheet(STYLE.replace("@UI", fonts.UI).replace("@MONO", fonts.MONO).replace("@ASSETS", fonts.DIR.parent.as_posix()))
tips.install(app)
os.chdir(ROOT)  # пути картинок в пресетах относительные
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
    QTimer.singleShot(0, lambda: Dialog(w, T("Error"), f"{kind.__name__}: {str(value)[:160]}\nerror.log"))

sys.excepthook = report
if failed:
    Dialog(w, T("Fonts"), f"{T('Failed to load from')} {fonts.DIR}:\n" + "\n".join(failed))
sys.exit(app.exec())
