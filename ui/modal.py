import os
from pathlib import Path
import cv2, numpy as np
from PySide6.QtCore import Qt, QTimer, QDir, QStandardPaths
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import *
from ui.icons import icon
from ui.i18n import T
from ui.cursor import cur

def blurred(pixmap):
    ratio = pixmap.devicePixelRatio()
    img = pixmap.toImage().convertToFormat(QImage.Format_RGB888)
    w, h, line = img.width(), img.height(), img.bytesPerLine()
    arr = np.frombuffer(img.constBits(), np.uint8).reshape(h, line)[:, :w * 3].reshape(h, w, 3)
    arr = cv2.GaussianBlur(np.ascontiguousarray(arr), (0, 0), 7 * ratio)
    out = QPixmap.fromImage(QImage(arr.data, w, h, w * 3, QImage.Format_RGB888).copy())
    out.setDevicePixelRatio(ratio)
    return out

class Modal(QWidget):
    """Встроенное модальное окно поверх размытого интерфейса."""
    def __init__(self, win, title, w=420, h=190):
        if win.panel:
            win.panel.close_panel()
        win.close_popup()
        shot = win.shell.grab()
        super().__init__(win)
        self.win, self.card = win, None
        win.panel = self
        self.bg = QLabel(self, scaledContents=True)
        self.bg.setPixmap(blurred(shot))
        win.shell.setEnabled(False)  # клавиши и Tab не уходят на фон
        self.shade = QWidget(self)
        self.shade.setAttribute(Qt.WA_StyledBackground)
        self.shade.setStyleSheet("background:rgba(10,12,16,0.65)")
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
            self.bg.setGeometry(self.rect()); self.shade.setGeometry(self.rect())
            self.card.move((self.width() - self.card.width()) // 2, (self.height() - self.card.height()) // 2)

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
    def __init__(self, win, title, text="", value=None, on_ok=None, ok_text="OK", danger=False):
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
            row.addWidget(self.button(T("Cancel"), self.close_panel))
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
