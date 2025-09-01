from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
import sys

app = QApplication.instance() or QApplication([])
try:
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
except Exception:
    pass

from ui_components import TreeModel, create_sample_data

root = create_sample_data()
# ensure root has a file node at position 0
print('Before:')
for i, c in enumerate(root.children):
    print(i, c.name, c.node_type)

model = TreeModel(root)
# create an index for the file node (row 0)
index = model.index(0, 0, model.index(-1, 0) if model.index(-1,0).isValid() else model.index(0,0))
# simpler: parent is invalid, so index = model.index(0,0)
index = model.index(0,0)
print('Index valid:', index.isValid())
# call folderize_node via model method
try:
    model.folderize_node(index)
    print('\nAfter folderize:')
    for i, c in enumerate(root.children):
        print(i, c.name, c.node_type)
    # inspect new folder's children
    new_folder = root.children[0]
    for j, cc in enumerate(new_folder.children):
        print(' child', j, cc.name, cc.node_type)
except Exception as e:
    import traceback
    traceback.print_exc()

print('done')
