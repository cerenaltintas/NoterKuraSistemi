"""
Kalıcı uygulama ayarları (JSON tabanlı).
Kurum adı, logo, arşiv klasörü, çekiliş hızı.
"""
import os
import json
from pathlib import Path

_DEFAULT = {
    "institution": "",
    "logo_path":   "",
    "archive_dir": "",
    "draw_speed":  "normal",    # "slow" | "normal" | "fast"
    "auto_save":   True,
    "manual_columns": ["Ad Soyad", "TC Kimlik No", "Telefon", "E-Posta", "Grup/Açıklama"],
    # Geliştirici ve sürüm bilgileri
    "app_version": "v2.0.0",
    "developer_name": "NoterKura",
    "developer_email": "info@noterkura.local",
    "developer_copyright": "© 2026 NoterKura",
}

def get_data_dir() -> Path:
    appdata_dir = os.getenv("APPDATA")
    if appdata_dir:
        return Path(appdata_dir) / "NoterKuraSistemi"
    return Path.home() / ".NoterKuraSistemi"

_CONFIG_PATH = get_data_dir() / "settings.json"


def load() -> dict:
    try:
        if _CONFIG_PATH.exists():
            data = json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
            return {**_DEFAULT, **data}
    except Exception:
        pass
    return dict(_DEFAULT)


def save(settings: dict):
    _CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    _CONFIG_PATH.write_text(
        json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def get(key: str, default=None):
    return load().get(key, default)


def set_value(key: str, value):
    s = load()
    s[key] = value
    save(s)
