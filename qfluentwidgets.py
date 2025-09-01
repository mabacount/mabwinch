# Minimal compatibility shim for qfluentwidgets used by this project.
# This intentionally implements a tiny subset using PySide6 so the app can run.
from PySide6.QtWidgets import (QWidget, QMainWindow, QPushButton, QTextEdit, QLabel,
                               QVBoxLayout, QDialog, QLineEdit, QMessageBox,
                               QListWidget, QStackedWidget, QHBoxLayout, QSizePolicy, QListWidgetItem)
from PySide6.QtCore import Qt
from enum import Enum
import json
from pathlib import Path

class FluentIcon(Enum):
    EDIT = 1
    TEMPLATE = 2
    FORMAT = 3
    FOLDER = 4
    CODE = 5
    DOWNLOAD = 6
    DELETE = 7
    SAVE = 8

class FluentWindow(QMainWindow):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # a simple navigation + stacked central widget so subinterfaces are visible
        self._subinterfaces = []
        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        # left navigation list
        self._nav = QListWidget(central)
        self._nav.setMaximumWidth(200)
        try:
            self._nav.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        except Exception:
            pass

        # stacked area for pages
        self._stack = QStackedWidget(central)

        layout.addWidget(self._nav)
        layout.addWidget(self._stack)

        # wire navigation
        self._nav.currentRowChanged.connect(self._on_nav_changed)

    def addSubInterface(self, widget, icon, title):
        # store and show widget in the stacked area
        if widget is None:
            return

        # parent to stack so sizing/layouts behave
        try:
            widget.setParent(self._stack)
        except Exception:
            pass

        # ensure the widget expands to fill the stack area
        try:
            widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        except Exception:
            pass

        # ensure a layout exists on the widget so contained child widgets are visible
        try:
            if widget.layout() is None:
                widget.setLayout(QVBoxLayout())
        except Exception:
            pass

        self._subinterfaces.append((widget, icon, title))
        self._stack.addWidget(widget)
        item = QListWidgetItem(str(title))
        try:
            # small styling to improve visibility on dark themes
            self._nav.setStyleSheet("QListWidget { color: white; background: transparent; }")
        except Exception:
            pass
        self._nav.addItem(item)

        # if this is the first item, select it and ensure the stack shows it
        if self._stack.count() == 1:
            self._nav.setCurrentRow(0)
            try:
                self._stack.setCurrentIndex(0)
                w = self._stack.currentWidget()
                if w is not None and hasattr(w, 'show'):
                    try:
                        w.show()
                    except Exception:
                        pass
            except Exception:
                pass

    def _on_nav_changed(self, row: int):
        try:
            if 0 <= row < self._stack.count():
                self._stack.setCurrentIndex(row)
        except Exception:
            pass

    def switchTo(self, widget):
        # Programmatically select the given widget in the stack if present
        try:
            idx = self._stack.indexOf(widget)
            if idx != -1:
                self._stack.setCurrentIndex(idx)
                return
            # fallback: if widget was wrapped or reparented, try to find by objectName or same object
            for i in range(self._stack.count()):
                w = self._stack.widget(i)
                if w is widget:
                    self._stack.setCurrentIndex(i)
                    return
                try:
                    if hasattr(widget, 'objectName') and widget.objectName() and w.objectName() == widget.objectName():
                        self._stack.setCurrentIndex(i)
                        return
                except Exception:
                    continue
        except Exception:
            pass

def setTheme(value=None):
    """No-op theme setter for compatibility with original qfluentwidgets API."""
    return None

class PushButton(QPushButton):
    def __init__(self, icon=None, text="", parent=None):
        super().__init__(text, parent)

class PrimaryPushButton(PushButton):
    pass

class TextEdit(QTextEdit):
    pass

class SubtitleLabel(QLabel):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)

class SettingCardGroup(QWidget):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self._layout = QVBoxLayout(self)
    def addSettingCard(self, card):
        self._layout.addWidget(card)

class PushSettingCard(QPushButton):
    def __init__(self, title, icon=None, label=None, parent=None):
        super().__init__(label or title, parent)

class Dialog(QDialog):
    def __init__(self, title, content, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self._layout = QVBoxLayout(self)
    def addWidget(self, w):
        self._layout.addWidget(w)

class LineEdit(QLineEdit):
    pass

class MessageDialog:
    def __init__(self, title, content, parent=None):
        self.title = title
        self.content = content
        self.parent = parent
    def exec(self):
        QMessageBox.information(self.parent, self.title, self.content)

# Very small QConfig-like object
class ConfigItem:
    def __init__(self, section, key, default):
        self.section = section
        self.key = key
        self.default = default

class OptionsConfigItem(ConfigItem):
    def __init__(self, section, key, default, validator, restart=False):
        super().__init__(section, key, default)
        self.restart = restart

class OptionsValidator:
    def __init__(self, t):
        self.t = t

class Theme:
    AUTO = 'auto'

class QConfig:
    def __init__(self):
        self._data = {}
    @classmethod
    def fromFile(cls, path, items=None):
        c = cls()
        try:
            p = Path(path)
            if p.exists():
                c._data = json.loads(p.read_text())
        except Exception:
            c._data = {}
        return c
    def load(self, path):
        try:
            p = Path(path)
            if p.exists():
                self._data = json.loads(p.read_text())
        except Exception:
            self._data = {}
    def get(self, item):
        if isinstance(item, ConfigItem):
            return self._data.get(item.section, {}).get(item.key, item.default)
        return self._data.get(item, None)
    def set(self, item, value):
        if isinstance(item, ConfigItem):
            self._data.setdefault(item.section, {})[item.key] = value
        else:
            self._data[item] = value

# end shim
