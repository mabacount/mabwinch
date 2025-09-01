# data_model.py
import uuid
import weakref
from typing import List, Optional

class Node:
    """
    نشان‌دهنده یک آیتم واحد (فایل، پوشه یا کامنت) در سلسله مراتب است.
    این ساختار داده اصلی و مستقل از UI است.
    """
    def __init__(self, name: str, node_type: str = 'file', parent: Optional['Node'] = None, metadata: Optional[dict] = None):
        self.id: uuid.UUID = uuid.uuid4()
        self.name: str = name
        self.node_type: str = node_type  # 'file', 'folder', or 'comment'
        self.children: List['Node'] = []
        self.metadata: dict = metadata or {}
        self.is_expanded: bool = False
        # از یک مرجع ضعیف برای والد استفاده می‌شود تا از وابستگی‌های دایره‌ای جلوگیری شود
        self._parent = None
        if parent:
            self.parent = parent

    @property
    def parent(self) -> Optional['Node']:
        """والد را از مرجع ضعیف برمی‌گرداند."""
        if self._parent:
            return self._parent()
        return None

    @parent.setter
    def parent(self, parent_node: Optional['Node']):
        """والد را با استفاده از یک مرجع ضعیف تنظیم می‌کند."""
        self._parent = weakref.ref(parent_node) if parent_node else None

    def add_child(self, child_node: 'Node'):
        """یک فرزند به این گره اضافه کرده و والد آن را تنظیم می‌کند."""
        if child_node not in self.children:
            self.children.append(child_node)
            child_node.parent = self

    def insert_child(self, position: int, child_node: 'Node'):
        """یک فرزند را در موقعیت مشخصی درج می‌کند."""
        if child_node not in self.children:
            self.children.insert(position, child_node)
            child_node.parent = self

    def remove_child(self, child_node: 'Node'):
        """یک فرزند را از این گره حذف می‌کند."""
        if child_node in self.children:
            self.children.remove(child_node)
            child_node.parent = None

    def child(self, row: int) -> Optional['Node']:
        """فرزند را در اندیس ردیف مشخص شده برمی‌گرداند."""
        if 0 <= row < len(self.children):
            return self.children[row]
        return None

    def child_count(self) -> int:
        """تعداد فرزندان را برمی‌گرداند."""
        return len(self.children)

    def row(self) -> int:
        """اندیس این گره را در لیست فرزندان والدش برمی‌گرداند."""
        if self.parent:
            try:
                return self.parent.children.index(self)
            except ValueError:
                return 0
        return 0

    def __repr__(self) -> str:
        return f"Node(name='{self.name}', type='{self.node_type}')"