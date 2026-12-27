import os, re
from pathlib import Path
import cv2, numpy as np
from PySide6.QtCore import Qt, QTimer, QDir, QStandardPaths, QPoint, QRectF, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QImage, QPixmap, QPainter, QColor, QRegion
from PySide6.QtWidgets import *
from ui.icons import icon
from ui.i18n import T
from ui.cursor import cur
from core.templates import TEMPLATES, used_keys, free_key, CATEGORIES, CATEGORY

BASE = QColor("#16181D")
SHADE = QColor(12, 14, 18, 150)

def snapshot(shell):
    """Снимок фона в обычной памяти, без чтения OpenGL-буфера и системной светлой подложки."""
    ratio = shell.devicePixelRatioF()
    img = QImage(shell.size() * ratio, QImage.Format_RGB32)
    img.setDevicePixelRatio(ratio)
    img.fill(BASE)
    g = QPainter(img)
    g.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
    canvas = shell.canvas
    view = canvas.viewport()
    # сетка, ноды и нити рисуются прямо из сцены: QOpenGLWidget не участвует
    canvas.render(g, QRectF(view.rect().translated(view.mapTo(shell, QPoint()))), view.rect())
    panels = [w for w in canvas.children() if isinstance(w, QWidget) and w is not view]
    for w in (*panels, shell.title, shell.title.burger):
        if w.isVisible() and not isinstance(w, QScrollBar) and not w.objectName().startswith("qt_"):
            w.render(g, w.mapTo(shell, QPoint()), QRegion(), QWidget.DrawChildren)
    g.end()
    return img

def blurred(img):
    """Размытие на четверти разрешения: быстро даже на 4K."""
    ratio = img.devicePixelRatio()
    img = img.convertToFormat(QImage.Format_RGB888)
    w, h, line = img.width(), img.height(), img.bytesPerLine()
    arr = np.frombuffer(img.constBits(), np.uint8).reshape(h, line)[:, :w * 3].reshape(h, w, 3)
    small = cv2.resize(np.ascontiguousarray(arr), (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 1.3 * ratio, borderType=cv2.BORDER_REPLICATE)
    h, w = small.shape[:2]
    return QPixmap.fromImage(QImage(small.data, w, h, w * 3, QImage.Format_RGB888).copy())

class Modal(QWidget):
    """Встроенное модальное окно поверх размытого интерфейса."""
    def __init__(self, win, title, w=420, h=190):
        if win.panel:
            win.panel.close_panel()
        win.close_popup()
        shot = blurred(snapshot(win.shell))
        super().__init__(win)
        self.win, self.card = win, None
        win.panel = self
        self.shot, self.back = shot, None  # back: готовый фон под текущий размер
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        win.shell.setEnabled(False)  # клавиши и Tab не уходят на фон
        self.card = QFrame(self, objectName="modal")
        self.card.setFixedSize(w, h)
        self.box = QVBoxLayout(self.card)
        head = QHBoxLayout()
        head.addWidget(QLabel(title)); head.addStretch()
        head.addWidget(self.button("✕", self.close_panel))
        self.box.addLayout(head)
        self.setGeometry(win.rect()); self.show(); self.raise_(); self.setFocus()

    def button(self, text, slot):
        b = QPushButton(text)
        b.setCursor(cur("hand"))
        b.clicked.connect(lambda *_: slot())
        return b

    def resizeEvent(self, e):
        if self.card:
            self.card.move((self.width() - self.card.width()) // 2, (self.height() - self.card.height()) // 2)

    def paintEvent(self, _):
        ratio = self.devicePixelRatioF()
        size = self.size() * ratio
        if self.back is None or self.back.size() != size:  # блюр и затемнение считаются один раз, не каждый кадр
            self.back = self.shot.scaled(size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            self.back.setDevicePixelRatio(ratio)
            g = QPainter(self.back)
            g.fillRect(self.rect(), SHADE)
            g.end()
        QPainter(self).drawPixmap(0, 0, self.back)

    def mousePressEvent(self, e):
        if not self.card.geometry().contains(e.position().toPoint()):
            self.close_panel()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close_panel()

    def close_panel(self):
        if self.win.panel is self:
            self.win.panel = None
            self.win.shell.setEnabled(True)
        self.hide(); self.deleteLater()

class Dialog(Modal):
    """Ввод имени (value), подтверждение или сообщение. on_ok(text) может вернуть False."""
    def __init__(self, win, title, text="", value=None, on_ok=None, ok_text="OK", danger=False, cancel_text="Cancel"):
        super().__init__(win, title)
        long = "\n" in text and on_ok is not None and value is None
        label = QLabel("" if long else text, wordWrap=True)
        label.setTextFormat(Qt.PlainText)
        self.box.addWidget(label)
        if long:  # прокручиваемый список: ни одна команда не должна быть обрезана
            self.card.setFixedSize(520, 340)
            view = QPlainTextEdit(text, readOnly=True)
            view.setStyleSheet("background:transparent;border:0")
            self.box.addWidget(view, 1)
            self.resizeEvent(None)
        self.edit = None
        if value is not None:
            self.edit = QLineEdit(value)
            self.box.addWidget(self.edit)
        def ok():
            if not on_ok or on_ok(self.edit.text() if self.edit else "") is not False:
                self.close_panel()
            else:
                label.setText(T("Name is empty or already used"))
        row = QHBoxLayout(); row.addStretch()
        if on_ok:
            row.addWidget(self.button(T(cancel_text), self.close_panel))
        confirm = self.button(ok_text, ok)
        if danger:
            confirm.setObjectName("danger")
        row.addWidget(confirm)
        self.box.addStretch(); self.box.addLayout(row)
        if self.edit:
            self.edit.returnPressed.connect(ok)
            self.edit.selectAll(); self.edit.setFocus()

class FileDialog(Modal):
    """Выбор файла внутри окна. save: имя по умолчанию для сохранения, иначе открытие."""
    def __init__(self, win, title, folder, suffixes, done, save=None, cancelled=None):
        super().__init__(win, title, 580, 440)
        self.suffixes, self.done, self.save, self.cancelled = suffixes, done, save, cancelled
        self.folder, self.confirmed, self.chosen = Path.home(), None, False
        places = QHBoxLayout()
        std = QStandardPaths.writableLocation
        spots = [(T("Home"), str(Path.home())), (T("Desktop"), std(QStandardPaths.DesktopLocation)),
                 (T("Documents"), std(QStandardPaths.DocumentsLocation)), (T("Downloads"), std(QStandardPaths.DownloadLocation))]
        if os.name == "nt":
            spots += [(d.absolutePath()[:2], d.absolutePath()) for d in QDir.drives()]
        for text, path in spots:
            places.addWidget(self.button(text, lambda p=path: self.open_dir(p)))
        places.addStretch()
        row = QHBoxLayout()
        up = self.button("↑", lambda: self.open_dir(self.folder.parent))
        self.path = QLineEdit()
        self.path.returnPressed.connect(lambda: self.open_dir(self.path.text()))
        row.addWidget(up); row.addWidget(self.path)
        self.items = QListWidget()
        self.items.itemClicked.connect(self.pick)
        self.items.itemActivated.connect(self.activate)
        self.items.itemDoubleClicked.connect(self.activate)
        self.items.viewport().setCursor(cur("hand"))
        self.note = QLabel(wordWrap=True)
        self.name = QLineEdit(save or "")
        self.name.setPlaceholderText(T("File name"))
        self.name.returnPressed.connect(self.accept)
        bottom = QHBoxLayout()
        bottom.addWidget(self.name, 1)
        bottom.addWidget(self.button(T("Cancel"), self.close_panel))
        bottom.addWidget(self.button(T("Save") if save else T("Open"), self.accept))
        self.box.addLayout(places); self.box.addLayout(row)
        self.box.addWidget(self.items, 1); self.box.addWidget(self.note); self.box.addLayout(bottom)
        self.open_dir(folder if Path(folder).is_dir() else Path.home())

    def open_dir(self, folder):
        folder = Path(folder)
        try:
            entries = [p for p in folder.iterdir() if not p.name.startswith(".")
                       and (p.is_dir() or p.suffix.lower() in self.suffixes)]
        except OSError:
            self.note.setText(T("Cannot open this folder"))
            return
        self.folder = folder
        self.path.setText(str(folder)); self.note.clear(); self.items.clear()
        for p in sorted(entries, key=lambda p: (not p.is_dir(), p.name.lower())):
            item = QListWidgetItem(icon("folder" if p.is_dir() else "file"), p.name, self.items)
            item.setData(Qt.UserRole, str(p))

    def pick(self, item):
        path = Path(item.data(Qt.UserRole))
        if not path.is_dir():
            self.name.setText(path.name)

    def activate(self, item):
        path = Path(item.data(Qt.UserRole))
        if path.is_dir():
            QTimer.singleShot(0, lambda: self.open_dir(path))  # не очищать список внутри его же сигнала
        else:
            self.name.setText(path.name)
            self.accept()

    def accept(self):
        if self.chosen or not self.name.text().strip():
            return
        path = self.folder / self.name.text().strip()
        if path.is_dir():
            return self.open_dir(path)
        if self.save:
            if path.suffix.lower() not in self.suffixes:
                path = path.with_name(path.name + self.suffixes[0])
            if path.exists() and self.confirmed != path:
                self.confirmed = path
                return self.note.setText(T("File exists. Press Save again to replace it."))
        elif not path.is_file():
            return self.note.setText(T("File not found"))
        self.chosen = True
        self.close_panel()
        QTimer.singleShot(0, lambda: self.done(str(path)))

    def close_panel(self):
        super().close_panel()
        if not self.chosen and self.cancelled:
            callback, self.cancelled = self.cancelled, None
            QTimer.singleShot(0, callback)

CARD = """QPushButton#template{background:rgba(255,255,255,10);border:1px solid rgba(255,255,255,32);border-radius:10px}
QPushButton#template:hover{background:rgba(255,255,255,22)}
QPushButton#template:checked{background:rgba(56,189,248,30);border:1px solid #38BDF8}
QPushButton#template QLabel{background:transparent;border:0}"""

SCROLL = """QScrollArea,QWidget#cards{background:transparent;border:0}
QScrollBar:vertical{background:transparent;width:8px;margin:0}
QScrollBar::handle:vertical{background:rgba(255,255,255,45);border-radius:4px;min-height:36px}
QScrollBar::handle:vertical:hover{background:#38BDF8}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent}"""
CHIP = "QPushButton{padding:4px 14px;border-radius:11px}QPushButton:checked{background:rgba(56,189,248,45);border:1px solid #38BDF8}"

class SmoothScroll(QScrollArea):
    def __init__(self):
        super().__init__(widgetResizable=True, frameShape=QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet(SCROLL)
        self.anim = QPropertyAnimation(self.verticalScrollBar(), b"value", self)
        self.anim.setDuration(180)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)

    def wheelEvent(self, e):
        if e.pixelDelta().y():  # тачпад прокручивает плавно сам
            return super().wheelEvent(e)
        bar = self.verticalScrollBar()
        base = self.anim.endValue() if self.anim.state() == QPropertyAnimation.Running else bar.value()
        self.anim.stop()
        self.anim.setStartValue(bar.value())
        self.anim.setEndValue(max(0, min(bar.maximum(), base - e.angleDelta().y())))
        self.anim.start()

class NewMacroDialog(Modal):
    """Имя и шаблон нового макроса. done(name, kind, key)."""
    def __init__(self, win, macros, done):
        super().__init__(win, T("New Macro"), 860, 600)
        self.macros, self.done, self.typed = macros, done, False
        self.cards, self.category, self.columns = [], "All", 0
        self.edit = QLineEdit(placeholderText=T("Macro name"))
        self.edit.textEdited.connect(lambda text: setattr(self, "typed", bool(text.strip())))
        self.edit.returnPressed.connect(self.accept)
        self.box.addWidget(self.edit)
        self.box.addWidget(QLabel(T("Choose Template")))
        chips, self.filters = QHBoxLayout(), QButtonGroup(self)
        for name in CATEGORIES:
            chip = self.button(T(name), lambda n=name: self.show_category(n))
            chip.setCheckable(True); chip.setChecked(name == "All")
            chip.setStyleSheet(CHIP); chip.setFocusPolicy(Qt.NoFocus)
            self.filters.addButton(chip); chips.addWidget(chip)
        chips.addStretch()
        self.box.addLayout(chips)
        holder = QWidget(objectName="cards")
        self.grid = QGridLayout(holder); self.grid.setSpacing(8)
        self.grid.setContentsMargins(0, 0, 4, 0); self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.scroll = SmoothScroll()
        self.scroll.setWidget(holder)
        self.group, used = QButtonGroup(self), used_keys(macros, win.cfg)
        for i, (kind, ico, title, text, preferred) in enumerate(TEMPLATES):
            key = free_key(preferred, used) if preferred else ""
            card = self.button("", lambda k=kind, t=title, h=key: self.select(k, t, h))
            card.setObjectName("template"); card.setStyleSheet(CARD)
            card.setCheckable(True); card.setFixedHeight(92); card.setFocusPolicy(Qt.NoFocus)
            self.group.addButton(card)
            row = QHBoxLayout(card); row.setContentsMargins(10, 8, 8, 8); row.setSpacing(10)
            image = QLabel(); image.setPixmap(icon(ico, "#38BDF8").pixmap(24, 24))
            column = QVBoxLayout(); column.setSpacing(2)
            name = QLabel(T(title), wordWrap=True); name.setStyleSheet("font-weight:600")
            about = QLabel(T(text).format(key=key or "—"), wordWrap=True); about.setStyleSheet("font-size:11px;color:#9aa3b5")
            column.addWidget(name); column.addWidget(about)
            row.addWidget(image); row.addLayout(column, 1)
            for part in (image, name, about):
                part.setAttribute(Qt.WA_TransparentForMouseEvents)
            self.cards.append((kind, card, (kind, title, key)))
            if kind == "empty":
                card.setChecked(True)
        self.box.addWidget(self.scroll, 1)
        self.note = QLabel()
        self.box.addWidget(self.note)
        row = QHBoxLayout(); row.addStretch()
        row.addWidget(self.button(T("Cancel"), self.close_panel))
        row.addWidget(self.button(T("Create"), self.accept))
        self.box.addLayout(row)
        self.fit()
        self.select("empty", "Empty Canvas", "")

    def fit(self):
        """Размер окна выбора и число колонок под текущее окно программы."""
        w, h = min(860, self.win.width() - 32), min(620, self.win.height() - 32)
        self.card.setFixedSize(w, h)
        self.columns = 3 if w >= 800 else 2
        self.card_width = (w - 60) // self.columns
        self.show_category(self.category)
        Modal.resizeEvent(self, None)

    def show_category(self, name):
        self.category = name
        for _, card, _ in self.cards:
            self.grid.removeWidget(card)
            card.hide()
        shown = [c for c in self.cards if name == "All" or CATEGORY[c[0]] == name]
        for i, (_, card, _) in enumerate(shown):
            card.setFixedWidth(self.card_width)
            self.grid.addWidget(card, i // self.columns, i % self.columns)
            card.show()
        self.scroll.verticalScrollBar().setValue(0)
        if shown and hasattr(self, "kind") and self.kind not in [c[0] for c in shown]:
            shown[0][1].setChecked(True)  # нельзя создать шаблон, которого не видно
            self.select(*shown[0][2])

    def resizeEvent(self, e):
        if getattr(self, "cards", None):
            self.fit()
        else:
            super().resizeEvent(e)

    def select(self, kind, title, key):
        self.kind, self.key = kind, key
        if not self.typed:  # своё имя пользователя не трогаем
            base = T("New Macro" if kind == "empty" else title)
            n = 1
            while (self.macros / f"{base} {n}.json").exists():
                n += 1
            self.edit.setText(f"{base} {n}")
            self.edit.selectAll()
        self.edit.setFocus()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter):
            return self.accept()
        super().keyPressEvent(e)

    def accept(self):
        name = re.sub(r'[\\/:*?"<>|]', "", self.edit.text()).strip()
        if not name or (self.macros / f"{name}.json").exists():
            return self.note.setText(T("Name is empty or already used"))
        if self.win.panel is not self:  # уже закрывается: не создавать дважды
            return
        self.close_panel()
        self.done(name, self.kind, self.key)
