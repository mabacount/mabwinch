# utils.py
from qfluentwidgets import MessageDialog
from PySide6.QtWidgets import QWidget

def show_error_dialog(title: str, content: str, parent: QWidget):
    """یک دیالوگ پیام خطای استاندارد نمایش می‌دهد."""
    dialog = MessageDialog(title, content, parent)
    dialog.exec()