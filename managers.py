# managers.py
import os
import json
# وارد کردن مستقیم ثابت‌های مسیر از config
from config import TEMPLATE_DIR, APP_DATA_DIR
from data_model import Node
from file_operations import tree_to_json, json_to_tree

class TemplateManager:
    def __init__(self):
        # استفاده از ثابت مسیر
        self.template_dir = TEMPLATE_DIR

    def list_templates(self) -> list[str]:
        """لیستی از نام تمپلیت‌های ذخیره شده را برمی‌گرداند."""
        templates = []
        for filename in os.listdir(self.template_dir):
            if filename.endswith(".json"):
                templates.append(os.path.splitext(filename)[0])
        return sorted(templates)

    def save_template_from_tree(self, root_node: Node, name: str) -> bool:
        """درخت گره داده شده را به عنوان یک تمپلیت JSON ذخیره می‌کند."""
        if not name.strip():
            return False
            
        json_string = tree_to_json(root_node)
        filepath = self.template_dir / f"{name}.json"
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(json_string)
            return True
        except IOError as e:
            print(f"خطا در ذخیره تمپلیت '{name}': {e}")
            return False

    def load_template_to_tree(self, name: str) -> Node | None:
        """یک درخت گره را از یک تمپلیت JSON بارگذاری می‌کند."""
        filepath = self.template_dir / f"{name}.json"
        if not os.path.exists(filepath):
            return None
            
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                json_string = f.read()
            return json_to_tree(json_string)
        except (IOError, json.JSONDecodeError) as e:
            print(f"خطا در بارگذاری تمپلیت '{name}': {e}")
            return None

    def delete_template(self, name: str) -> bool:
        """یک فایل تمپلیت را حذف می‌کند."""
        filepath = self.template_dir / f"{name}.json"
        if not os.path.exists(filepath):
            return False
        try:
            os.remove(filepath)
            return True
        except OSError as e:
            print(f"خطا در حذف تمپلیت '{name}': {e}")
            return False

class FormatManager:
    def __init__(self):
        # استفاده از ثابت مسیر
        self.formats_path = APP_DATA_DIR / "formats.json"
        self.formats = self._load_formats()

    def _load_formats(self) -> dict:
        """تعاریف فرمت را از formats.json بارگذاری می‌کند."""
        if not os.path.exists(self.formats_path):
            return {}
        try:
            with open(self.formats_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (IOError, json.JSONDecodeError):
            return {}

    def _save_formats(self):
        """تعاریف فرمت فعلی را در formats.json ذخیره می‌کند."""
        try:
            with open(self.formats_path, 'w', encoding='utf-8') as f:
                json.dump(self.formats, f, indent=2)
        except IOError as e:
            print(f"خطا در ذخیره فرمت‌ها: {e}")

    def get_format_settings(self, extension: str) -> dict | None:
        """تنظیمات یک پسوند مشخص را دریافت می‌کند (مثلاً '.txt')."""
        return self.formats.get(extension.lower())

    def set_format_setting(self, extension: str, color: str | None, default_content_path: str | None):
        """تنظیمات یک پسوند مشخص را تنظیم می‌کند."""
        ext_key = extension.lower()
        if not ext_key.startswith('.'):
            ext_key = '.' + ext_key
            
        if ext_key not in self.formats:
            self.formats[ext_key] = {}
            
        if color:
            self.formats[ext_key]['color'] = color
        if default_content_path:
            self.formats[ext_key]['default_content_path'] = default_content_path
            
        self._save_formats()
