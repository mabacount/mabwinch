from PySide6.QtWidgets import QApplication, QPushButton
from PySide6.QtCore import Qt
import sys

app = QApplication.instance() or QApplication([])
try:
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
except Exception:
    pass

from main import MainWindow
w = MainWindow()
print('MainWindow created')

buttons = w.findChildren(QPushButton)
print(f'Found {len(buttons)} QPushButton instances:')
for b in buttons:
    try:
        txt = b.text()
    except Exception:
        txt = '<error retrieving text>'
    print(f' - objectName={b.objectName()!r}, text={txt!r}, parent={type(b.parent()).__name__}')

# also check PushSettingCard list by searching child widgets in templatesView
try:
    tv = w.templatesView
    l = tv.template_list
    print('\nTemplatesView buttons:')
    for b in tv.findChildren(QPushButton):
        print('  ', b.text())
except Exception:
    pass

# cleanup
try:
    w.deleteLater()
except Exception:
    pass
try:
    app.quit()
except Exception:
    pass
print('done')
