from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "tips"
DB_FILENAME = "tips.db"


def get_data_dir() -> Path:
    home = Path.home()

    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / APP_NAME

    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        base_dir = Path(appdata) if appdata else home / "AppData" / "Roaming"
        return base_dir / APP_NAME

    xdg_data_home = os.environ.get("XDG_DATA_HOME")
    base_dir = Path(xdg_data_home) if xdg_data_home else home / ".local" / "share"
    return base_dir / APP_NAME


def get_db_path() -> Path:
    return get_data_dir() / DB_FILENAME


def ensure_db_directory(db_path: Path | None = None) -> Path:
    target = db_path or get_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    return target
