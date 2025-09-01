# main.py
import sys
import os
import argparse
from PySide6.QtCore import Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication
# Temporary debug: detect any QWidget constructions before QApplication exists
import sys, traceback
from PySide6.QtWidgets import QWidget as _QWidget
_orig_QWidget_init = _QWidget.__init__
def _debug_QWidget_init(self, *args, **kwargs):
    # If QApplication not created yet, print a stack to find the culprit
    try:
        from PySide6.QtWidgets import QApplication as _QApp
        if _QApp.instance() is None:
            print('\n=== WIDGET CREATED BEFORE QApplication ===', file=sys.stderr)
            print('Widget class:', type(self), file=sys.stderr)
            traceback.print_stack(file=sys.stderr)
    except Exception:
        pass
    return _orig_QWidget_init(self, *args, **kwargs)
_QWidget.__init__ = _debug_QWidget_init
# فقط کتابخانه‌های ضروری و پایه در اینجا import می‌شوند
# MainWindow will be defined after QApplication is created to avoid QWidget-before-QApplication errors

if __name__ == "__main__":
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    
    # 1. اولین و مهم‌ترین قدم: ساخت QApplication
    app = QApplication(sys.argv)
    
    # 2. حالا که app وجود دارد، می‌توانیم ماژول‌های برنامه را با خیال راحت import کنیم
    from utils import show_error_dialog
    # Import FluentWindow and other GUI classes now that QApplication exists
    from qfluentwidgets import FluentWindow, setTheme
    from qfluentwidgets import FluentIcon as FIF
    # Import views and managers
    from ui_components import EditorView, TemplatesView, FormatsView
    from managers import TemplateManager, FormatManager

    class MainWindow(FluentWindow):
        def __init__(self):
            from config import cfg, themeConfig, widthConfig, heightConfig
            super().__init__()
            self.setAcceptDrops(True)
            self.template_manager = TemplateManager()
            self.format_manager = FormatManager()
            self.initWindow(cfg, themeConfig, widthConfig, heightConfig)

            self.editorView = EditorView(self.format_manager, self)
            self.templatesView = TemplatesView(self.template_manager, self)
            self.formatsView = FormatsView(self.format_manager, self)

            self.templatesView.template_loaded.connect(self.editorView.load_root_node)
            self.initNavigation()
            self.templatesView.refresh_template_list()

        def initWindow(self, cfg, themeConfig, widthConfig, heightConfig):
            self.resize(cfg.get(widthConfig), cfg.get(heightConfig))
            self.setWindowTitle("ArchiveWinch")
            setTheme(cfg.get(themeConfig))

        def initNavigation(self):
            self.addSubInterface(self.editorView, FIF.EDIT, "Structure Editor")
            self.addSubInterface(self.templatesView, FIF.TEMPLATE, "Templates")
            self.addSubInterface(self.formatsView, FIF.FORMAT, "Formats")

        def closeEvent(self, event):
            from config import cfg, widthConfig, heightConfig
            cfg.set(widthConfig, self.width())
            cfg.set(heightConfig, self.height())
            super().closeEvent(event)

        def dragEnterEvent(self, event: QDragEnterEvent):
            if event.mimeData().hasUrls():
                urls = event.mimeData().urls()
                if len(urls) == 1 and urls[0].isLocalFile() and os.path.isdir(urls[0].toLocalFile()):
                    event.acceptProposedAction()

        def dropEvent(self, event: QDropEvent):
            if event.mimeData().hasUrls():
                path = event.mimeData().urls()[0].toLocalFile()
                self.editorView.load_path(path)
                self.switchTo(self.editorView)

    parser = argparse.ArgumentParser(description="ArchiveWinch: File Structure Engineering Tool")
    parser.add_argument(
        "--analyze-path",
        type=str,
        help="Launch the application and analyze the specified directory path."
    )
    args = parser.parse_args()
    
    # 3. ساخت پنجره اصلی
    window = MainWindow()
    
    # --- رفع خطای نوشتاری ---
    # از 'args.analyze_path' به جای 'args.analyze-path' استفاده می‌شود
    if args.analyze_path:
        path_to_analyze = os.path.abspath(args.analyze_path)
        if os.path.isdir(path_to_analyze):
            window.switchTo(window.editorView)
            window.editorView.load_path(path_to_analyze)
        else:
            show_error_dialog("Invalid Path", f"The path provided via --analyze-path is not a valid directory:\n\n{path_to_analyze}", window)

    window.show()
    sys.exit(app.exec())

