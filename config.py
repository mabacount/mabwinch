# config.py
import os
from pathlib import Path
from qfluentwidgets import QConfig, ConfigItem, OptionsConfigItem, OptionsValidator, Theme

# --- تعریف مسیرها ---
APP_DATA_DIR = Path(os.getenv("APPDATA") or os.path.expanduser("~/.config")) / "ArchiveWinch"
TEMPLATE_DIR = APP_DATA_DIR / "templates"

# --- تعریف کلیدهای پیکربندی ---
# این اشیاء در لحظه import ساخته می‌شوند، اما چون ما import را به تعویق می‌اندازیم، مشکلی پیش نمی‌آید
themeConfig = OptionsConfigItem("Appearance", "Theme", Theme.AUTO, OptionsValidator(Theme), restart=True)
widthConfig = ConfigItem("UserState", "Width", 1200)
heightConfig = ConfigItem("UserState", "Height", 800)

# --- ایجاد و بارگذاری شیء پیکربندی ---
cfg = QConfig()
config_path = APP_DATA_DIR / "config.json"
config_path.parent.mkdir(parents=True, exist_ok=True)
cfg.load(str(config_path))


def ensure_app_folders():
    """اطمینان حاصل می‌کند که پوشه‌های داده برنامه وجود دارند."""
    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)

# در زمان import، این تابع فراخوانی می‌شود
ensure_app_folders()

