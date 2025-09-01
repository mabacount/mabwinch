# ui_components.py
import os
import ctypes
import typing
from typing import Any, Sequence, Union, Optional, cast, TYPE_CHECKING
from PySide6.QtCore import QAbstractItemModel, QModelIndex, Qt, QMimeData, Signal, QPersistentModelIndex
from PySide6.QtGui import QKeyEvent, QColor
# تغییر: QSplitter به لیست واردات اضافه شد
from PySide6.QtWidgets import (QTreeView, QWidget, QVBoxLayout, QHBoxLayout, QFileDialog, QListWidget, 
                               QInputDialog, QListWidgetItem, QSplitter)
from qfluentwidgets import (PushButton, FluentIcon, TextEdit, PrimaryPushButton, SubtitleLabel,
                            SettingCardGroup, PushSettingCard, Dialog, LineEdit)
# تغییر: وارد کردن Splitter از qfluentwidgets حذف شد
from data_model import Node
from file_operations import tree_from_path, tree_to_json, json_to_tree, apply_json_to_fs
from managers import TemplateManager, FormatManager
from utils import show_error_dialog

if TYPE_CHECKING:
    # Provide a name for the TreeModel type for type checkers
    from typing import Protocol
    class _TreeModelProto(Protocol):
        def create_sibling_node(self, index: QModelIndex): ...
        def create_child_node(self, index: QModelIndex): ...
        def indent_node(self, index: QModelIndex): ...
        def unindent_node(self, index: QModelIndex): ...
    TreeModelType = _TreeModelProto
else:
    TreeModelType = Any

# --- مدل داده برای TreeView ---
class TreeModel(QAbstractItemModel):
    MIME_TYPE = "application/vnd.archivewinch.node"

    def __init__(self, root_node: Node, format_manager: Optional[FormatManager] = None, parent=None):
        super().__init__(parent)
        self._root_node = root_node
        # optional FormatManager to control per-extension coloring
        self.format_manager = format_manager

    def rowCount(self, parent: Union[QModelIndex, QPersistentModelIndex] = QModelIndex()) -> int:  # type: ignore[override]
        if not parent.isValid():
            parent_node = self._root_node
        else:
            parent_node = parent.internalPointer()
        return parent_node.child_count()

    def columnCount(self, parent: Union[QModelIndex, QPersistentModelIndex] = QModelIndex()) -> int:  # type: ignore[override]
        return 1

    def data(self, index: Union[QModelIndex, QPersistentModelIndex], role: int = Qt.ItemDataRole.DisplayRole) -> Any:  # type: ignore[override]
        if not index.isValid():
            return None
        node = index.internalPointer()
        
        if role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole:
            return node.name
        # Foreground color may be provided by FormatManager based on extension
        if role == Qt.ItemDataRole.ForegroundRole:
            try:
                if self.format_manager and node.node_type == 'file':
                    _, ext = os.path.splitext(node.name)
                    fmt = self.format_manager.get_format_settings(ext)
                    if fmt and 'color' in fmt and fmt['color']:
                        return QColor(fmt['color'])
            except Exception:
                pass
            
        # در آینده برای آیکون‌ها و رنگ‌ها گسترش می‌یابد
        return None

    def setData(self, index: Union[QModelIndex, QPersistentModelIndex], value: Any, role: int = Qt.ItemDataRole.EditRole) -> bool:  # type: ignore[override]
        if not index.isValid() or role != Qt.ItemDataRole.EditRole:
            return False
            
        node = index.internalPointer()
        if not str(value).strip(): # اجازه نام خالی نده
            return False
            
        node.name = str(value)
        self.dataChanged.emit(index, index, [role])
        return True

    def parent(self, index: Union[QModelIndex, QPersistentModelIndex]) -> QModelIndex:  # type: ignore[override]
        if not index.isValid():
            return QModelIndex()
            
        child_node = index.internalPointer()
        parent_node = child_node.parent
        
        if parent_node == self._root_node or parent_node is None:
            return QModelIndex()
            
        return self.createIndex(parent_node.row(), 0, parent_node)

    def index(self, row: int, column: int, parent: Union[QModelIndex, QPersistentModelIndex] = QModelIndex()) -> QModelIndex:  # type: ignore[override]
        if not self.hasIndex(row, column, parent):
            return QModelIndex()
            
        if not parent.isValid():
            parent_node = self._root_node
        else:
            parent_node = parent.internalPointer()
            
        child_node = parent_node.child(row)
        if child_node:
            return self.createIndex(row, column, child_node)
            
        return QModelIndex()

    def flags(self, index: Union[QModelIndex, QPersistentModelIndex]) -> Qt.ItemFlag:  # type: ignore[override]
        if not index.isValid():
            return Qt.ItemFlag.ItemIsDropEnabled # اجازه drop در ریشه
            
        node = index.internalPointer()
        base_flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsDragEnabled
        
        if node.node_type == 'folder':
            base_flags |= Qt.ItemFlag.ItemIsDropEnabled
            
        return base_flags
        
    def insertRows(self, row: int, count: int, parent: Union[QModelIndex, QPersistentModelIndex] = QModelIndex()) -> bool:  # type: ignore[override]
        if not parent.isValid():
            parent_node = self._root_node
        else:
            parent_node = parent.internalPointer()
            
        self.beginInsertRows(parent, row, row + count - 1)
        for i in range(count):
            new_node = Node("New Item", "file")
            parent_node.insert_child(row + i, new_node)
        self.endInsertRows()
        return True

    def moveRows(self, source_parent_index, source_row, count, dest_parent_index, dest_child_row) -> bool:
        self.beginMoveRows(source_parent_index, source_row, source_row + count - 1, dest_parent_index, dest_child_row)
        
        source_parent_node = source_parent_index.internalPointer() if source_parent_index.isValid() else self._root_node
        dest_parent_node = dest_parent_index.internalPointer() if dest_parent_index.isValid() else self._root_node
        
        moved_nodes = []
        for i in range(count):
            moved_nodes.append(source_parent_node.children.pop(source_row))
            
        for i, node in enumerate(moved_nodes):
            dest_parent_node.insert_child(dest_child_row + i, node)
            
        self.endMoveRows()
        return True
        
    def create_sibling_node(self, index: QModelIndex):
        if not index.isValid():
            self.insertRows(self.rowCount(QModelIndex()), 1, QModelIndex())
            return
            
        parent_index = self.parent(index)
        insert_row = index.row() + 1
        self.insertRows(insert_row, 1, parent_index)

    def create_child_node(self, index: QModelIndex):
        if not index.isValid():
            return
            
        node = index.internalPointer()
        if node.node_type == 'folder':
            insert_row = self.rowCount(index)
            self.insertRows(insert_row, 1, index)
        elif node.node_type == 'file':
            self.folderize_node(index)

    def folderize_node(self, index: QModelIndex):
        file_node = index.internalPointer()
        parent_index = self.parent(index)
        original_row = file_node.row()
        
        folder_name, _ = os.path.splitext(file_node.name)
        new_folder_node = Node(folder_name, 'folder')
        new_folder_node.is_expanded = True
        
        self.beginInsertRows(parent_index, original_row, original_row)
        parent_node = parent_index.internalPointer() if parent_index.isValid() else self._root_node
        parent_node.insert_child(original_row, new_folder_node)
        self.endInsertRows()
        
        new_folder_index = self.index(original_row, 0, parent_index)
        self.moveRows(parent_index, original_row + 1, 1, new_folder_index, 0)

    def indent_node(self, index: QModelIndex):
        if not index.isValid() or index.row() == 0:
            return
            
        current_parent_index = self.parent(index)
        new_parent_index = self.index(index.row() - 1, 0, current_parent_index)
        
        if not new_parent_index.isValid():
            return
            
        new_parent_node = new_parent_index.internalPointer()
        if new_parent_node.node_type != 'folder':
            return
            
        dest_row = self.rowCount(new_parent_index)
        self.moveRows(current_parent_index, index.row(), 1, new_parent_index, dest_row)

    def unindent_node(self, index: QModelIndex):
        if not index.isValid():
            return
            
        current_parent_index = self.parent(index)
        if not current_parent_index.isValid():
            return
            
        grandparent_index = self.parent(current_parent_index)
        dest_row = current_parent_index.row() + 1
        self.moveRows(current_parent_index, index.row(), 1, grandparent_index, dest_row)
        
    def supportedDropActions(self) -> Qt.DropAction:
        return Qt.DropAction.MoveAction

    def mimeTypes(self) -> list[str]:
        return [self.MIME_TYPE]

    def mimeData(self, indexes: Sequence[QModelIndex]) -> QMimeData:  # type: ignore[override]
        mime_data = QMimeData()
        if not indexes:
            return mime_data
            
        node = indexes[0].internalPointer()
        encoded_data = str(id(node)).encode()
        mime_data.setData(self.MIME_TYPE, encoded_data)
        return mime_data

    def dropMimeData(self, data: QMimeData, action: Qt.DropAction, row: int, column: int, parent: Union[QModelIndex, QPersistentModelIndex]) -> bool:  # type: ignore[override]
        if action == Qt.DropAction.IgnoreAction:
            return True
        if not data.hasFormat(self.MIME_TYPE):
            return False
            
        encoded_data = data.data(self.MIME_TYPE)
        try:
            # QByteArray has .data() which yields bytes
            raw = encoded_data.data()
            if isinstance(raw, (bytes, bytearray)):
                node_id = int(raw.decode())
            else:
                node_id = int(str(raw))
        except Exception:
            return False
        source_node = ctypes.cast(node_id, ctypes.py_object).value
        
        source_parent_index = self.parent(self.createIndex(source_node.row(), 0, source_node))
        source_row = source_node.row()
        
        dest_parent_index = parent
        dest_row = row
        if dest_row == -1: # Drop روی یک آیتم پوشه
            dest_row = self.rowCount(dest_parent_index)
            
        self.moveRows(source_parent_index, source_row, 1, dest_parent_index, dest_row)
        return True

# --- ویجت TreeView سفارشی ---
class HybridOutlineEditor(QTreeView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.configure_view()
        self.expanded.connect(self.on_expanded)
        self.collapsed.connect(self.on_collapsed)

    def configure_view(self):
        self.setHeaderHidden(True)
        self.setIndentation(20)
        self.setAlternatingRowColors(True)
        self.setSelectionMode(QTreeView.SelectionMode.SingleSelection)
        self.setDragDropMode(QTreeView.DragDropMode.InternalMove)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)

    def on_expanded(self, index: QModelIndex):
        if index.isValid():
            index.internalPointer().is_expanded = True

    def on_collapsed(self, index: QModelIndex):
        if index.isValid():
            index.internalPointer().is_expanded = False

    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        modifiers = event.modifiers()
        current_index = self.currentIndex()

        model = self.model()
        tree_model = cast(Any, model)

        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if not current_index.isValid():
                if hasattr(tree_model, 'create_sibling_node'):
                    tree_model.create_sibling_node(current_index)
            elif modifiers == Qt.KeyboardModifier.ShiftModifier:
                if hasattr(tree_model, 'create_child_node'):
                    tree_model.create_child_node(current_index)
            else:
                if hasattr(tree_model, 'create_sibling_node'):
                    tree_model.create_sibling_node(current_index)
            event.accept()
            return

        if key == Qt.Key.Key_Tab:
            if current_index.isValid() and hasattr(tree_model, 'indent_node'):
                tree_model.indent_node(current_index)
            event.accept()
            return

        if key == Qt.Key.Key_Backtab:
            if current_index.isValid() and hasattr(tree_model, 'unindent_node'):
                tree_model.unindent_node(current_index)
            event.accept()
            return

        super().keyPressEvent(event)

# --- نمای اصلی ویرایشگر ---
def create_sample_data() -> Node:
    """یک درخت نمونه برای نمایش اولیه ایجاد می‌کند."""
    root = Node("root", "folder")
    file1 = Node("document.txt", "file")
    folder1 = Node("project_folder", "folder")
    comment1 = Node("This is a comment.", "comment")
    root.add_child(file1)
    root.add_child(folder1)
    root.add_child(comment1)
    sub_file = Node("main.py", "file")
    folder1.add_child(sub_file)
    return root

class EditorView(QWidget):
    def __init__(self, format_manager: FormatManager, parent=None):
        super().__init__(parent)
        self.setObjectName("editor_view")
        self.format_manager = format_manager

        # --- Toolbar ---
        self.toolbar = QWidget(self)
        self.toolbar_layout = QHBoxLayout(self.toolbar)
        self.analyze_button = PushButton(FluentIcon.FOLDER, "Analyze Path")
        self.get_json_button = PushButton(FluentIcon.CODE, "Get JSON from Current Tree")
        self.toolbar_layout.addWidget(self.analyze_button)
        self.toolbar_layout.addWidget(self.get_json_button)
        self.toolbar_layout.addStretch(1)

        # --- Tree View ---
        self.tree_view_container = QWidget(self)
        tree_layout = QVBoxLayout(self.tree_view_container)
        tree_layout.setContentsMargins(0, 0, 0, 0)
        tree_layout.addWidget(self.toolbar)

        self.root_node = create_sample_data()
        self.model = TreeModel(self.root_node, self.format_manager)
        self.tree_view = HybridOutlineEditor(self)
        self.tree_view.setModel(self.model)
        tree_layout.addWidget(self.tree_view)

        # --- JSON Panel ---
        self.json_panel = QWidget(self)
        self.json_layout = QVBoxLayout(self.json_panel)
        self.json_input = TextEdit()
        self.json_input.setPlaceholderText("Paste JSON from AI here...")
        self.apply_json_button = PrimaryPushButton("Apply JSON to Target Path")
        self.json_layout.addWidget(SubtitleLabel("JSON I/O"))
        self.json_layout.addWidget(self.json_input)
        self.json_layout.addWidget(self.apply_json_button)

        # --- Splitter ---
        self.splitter = QSplitter(self)
        self.splitter.addWidget(self.tree_view_container)
        self.splitter.addWidget(self.json_panel)
        try:
            self.splitter.setSizes([750, 250])
        except Exception:
            pass

        # --- Main Layout ---
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.addWidget(self.splitter)
        self.setLayout(main_layout)

        # --- Connections ---
        self.analyze_button.clicked.connect(self.on_analyze_path)
        self.get_json_button.clicked.connect(self.on_get_json)
        self.apply_json_button.clicked.connect(self.on_apply_json)

    def on_analyze_path(self):
        path = QFileDialog.getExistingDirectory(self, "Select Directory to Analyze")
        if path:
            self.load_path(path)
            
    def load_path(self, path: str):
        new_root_node = tree_from_path(path)
        self.load_root_node(new_root_node)
        
    def load_root_node(self, root_node: Node):
        """Replace the current root node and update the model/view."""
        self.root_node = root_node
        self.model = TreeModel(self.root_node, self.format_manager)
        self.tree_view.setModel(self.model)

    def on_get_json(self):
        json_string = tree_to_json(self.root_node)
        self.json_input.setPlainText(json_string)

    def on_apply_json(self):
        json_string = self.json_input.toPlainText()
        if not json_string.strip():
            show_error_dialog("Error", "JSON input is empty.", self)
            return

        target_dir = QFileDialog.getExistingDirectory(self, "Select Target Directory to Apply Changes")
        if not target_dir:
            return
        
        try:
            apply_json_to_fs(json_string, target_dir)
            show_error_dialog("Success", f"Changes applied successfully to:\n{target_dir}", self)
            # Optionally, reload the view from the modified path
            self.load_path(target_dir)
        except Exception as e:
            show_error_dialog("Error Applying Changes", str(e), self)

# --- نمای مدیریت تمپلیت‌ها ---
class TemplatesView(QWidget):
    template_loaded = Signal(Node)

    def __init__(self, template_manager: TemplateManager, parent=None):
        super().__init__(parent)
        self.setObjectName("templates_view")
        self.manager = template_manager

        self.group = SettingCardGroup("Saved Templates", self)
        self.template_list = QListWidget()
        # SettingCardGroup expects a QWidget; wrap the list in a container to satisfy type checks
        list_container = QWidget()
        list_layout = QVBoxLayout(list_container)
        list_layout.setContentsMargins(0, 0, 0, 0)
        list_layout.addWidget(self.template_list)
        self.group.addSettingCard(cast(Any, list_container))

        self.load_button = PushSettingCard("Load Selected", FluentIcon.DOWNLOAD, "Load")
        self.delete_button = PushSettingCard("Delete Selected", FluentIcon.DELETE, "Delete")

        self.save_group = SettingCardGroup("Actions", self)
        self.save_button = PushSettingCard("Save Current Tree as Template", FluentIcon.SAVE, "Save")

        main_layout = QVBoxLayout(self)
        layout = QVBoxLayout()
        layout.addWidget(self.group)
        layout.addWidget(self.load_button)
        layout.addWidget(self.delete_button)
        layout.addSpacing(20)
        layout.addWidget(self.save_group)
        layout.addWidget(self.save_button)
        layout.addStretch(1)
        main_layout.addLayout(layout)

        # Connections
        self.load_button.clicked.connect(self.on_load_template)
        self.delete_button.clicked.connect(self.on_delete_template)
        self.save_button.clicked.connect(self.on_save_template)

        self.refresh_template_list()

    def refresh_template_list(self):
        self.template_list.clear()
        templates = self.manager.list_templates()
        self.template_list.addItems(templates)

    def on_load_template(self):
        selected_items = self.template_list.selectedItems()
        if not selected_items:
            show_error_dialog("No Selection", "Please select a template to load.", self)
            return

        template_name = selected_items[0].text()
        root_node = self.manager.load_template_to_tree(template_name)
        if root_node:
            self.template_loaded.emit(root_node)
            show_error_dialog("Success", f"Template '{template_name}' loaded.", self.window())
        else:
            show_error_dialog("Error", f"Failed to load template '{template_name}'.", self)

    def on_delete_template(self):
        selected_items = self.template_list.selectedItems()
        if not selected_items:
            show_error_dialog("No Selection", "Please select a template to delete.", self)
            return

        template_name = selected_items[0].text()
        if self.manager.delete_template(template_name):
            self.refresh_template_list()
        else:
            show_error_dialog("Error", f"Failed to delete template '{template_name}'.", self)

    def on_save_template(self):
        dialog = Dialog("Save Template", "Enter a name for the new template:", self.window())
        line_edit = LineEdit()
        dialog.addWidget(line_edit)

        if dialog.exec():
            name = line_edit.text()
            if name.strip():
                # This requires communication back to MainWindow to get the current tree
                # A signal from MainWindow or a direct link can solve this. For now, we assume we can get it.
                main_window = self.window()
                # access editorView defensively
                root_node = None
                if main_window and hasattr(main_window, 'editorView'):
                    root_view = getattr(main_window, 'editorView')
                    if hasattr(root_view, 'root_node'):
                        root_node = getattr(root_view, 'root_node')
                if root_node:
                    if self.manager.save_template_from_tree(root_node, name):
                        self.refresh_template_list()
                    else:
                        show_error_dialog("Error", "Failed to save template.", self)
            else:
                show_error_dialog("Invalid Name", "Template name cannot be empty.", self)

# --- نمای مدیریت فرمت‌ها ---
class FormatsView(QWidget):
    def __init__(self, format_manager: FormatManager, parent=None):
        super().__init__(parent)
        self.setObjectName("formats_view")
        self.label = SubtitleLabel("Formats View (Implementation Pending)", self)
        # Use AlignmentFlag and cast to ensure type compatibility
        # Set center alignment in a way compatible with different PySide6 versions
    # Alignment setting omitted for compatibility across PySide6 versions
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)

