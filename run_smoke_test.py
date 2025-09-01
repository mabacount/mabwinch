"""Smoke test: import MainWindow class and instantiate without exec() to catch initialization errors.
This avoids opening a full GUI event loop in headless CI.
"""
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

app = QApplication.instance() or QApplication([])
# set policy (same as main)
try:
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
except Exception:
    pass

from main import MainWindow

w = None
try:
    w = MainWindow()
    print('MainWindow instantiated OK')
except Exception as e:
    import traceback
    print('Exception during MainWindow init:')
    traceback.print_exc()
finally:
    # cleanup
    if w is not None:
        try:
            w.deleteLater()
        except Exception:
            pass
    try:
        app.quit()
    except Exception:
        pass

print('Smoke test finished')
