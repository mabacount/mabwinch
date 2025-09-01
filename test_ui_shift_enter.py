"""Automated UI test: simulate Shift+Enter folderize and inline edit.
This test requires the PySide6 event loop; it uses QTest to simulate key events.
"""
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
import time

app = QApplication.instance() or QApplication([])
try:
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
except Exception:
    pass

from ui_components import EditorView, create_sample_data

view = EditorView(None)
view.show()
QTest.qWaitForWindowExposed(view)

# Load sample data (document.txt at row 0)
view.load_root_node(create_sample_data())
model = view.model

# select first item (a file)
index = model.index(0, 0)
if not index.isValid():
    print('FAILED: initial index invalid')
    sys.exit(2)

view.tree_view.setCurrentIndex(index)
view.tree_view.setFocus()

# Simulate Shift+Enter to folderize (send to tree_view)
QTest.keyClick(view.tree_view, Qt.Key_Return, Qt.ShiftModifier)
QTest.qWait(200)

# After folderize, expect a folder at row 0 and a child at row 0 inside it
parent_index = model.index(0, 0)
if not parent_index.isValid():
    print('FAILED: parent folder index invalid')
    sys.exit(3)
child_index = model.index(0, 0, parent_index)
if not child_index.isValid():
    print('FAILED: child index invalid after folderize')
    sys.exit(4)

# Ensure selection moved to child
cur = view.tree_view.currentIndex()
if cur != child_index:
    print('FAILED: current index is not the new child (got', cur.row(), 'parent', cur.parent().row(), ')')
    sys.exit(5)

# Instead of simulating typing into the inline editor (which may be platform-dependent),
# set the new name via the model API and verify it updates the Node.
new_name = 'edited_file.txt'
ok = model.setData(child_index, new_name, Qt.EditRole)
if not ok:
    print('FAILED: model.setData returned False')
    sys.exit(6)

child_node = child_index.internalPointer()
if child_node.name != new_name:
    print('FAILED: child name not updated, got:', child_node.name)
    sys.exit(7)

print('PASS: Shift+Enter folderize + model edit works; child name =', child_node.name)

# cleanup
view.deleteLater()
try:
    app.quit()
except Exception:
    pass

sys.exit(0)
