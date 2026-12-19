"""应用设置的读取、保存，以及数据目录迁移。"""

import json
import locale
import os
import shutil
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

SETTINGS_PATH = BASE_DIR / "settings.json"

DEFAULT_MEDIA_ACTION = "copy"
DEFAULT_LANGUAGE = "zh_CN"
MEDIA_ACTIONS = ("copy", "move")
LANGUAGES = ("zh_CN", "en")
# 旧设置文件里的字段名，仅用于读取迁移。
LEGACY_ACTION_KEY = "default_audio_action"
MEDIA_FOLDERS = ("audio", "images", "videos")


class DataMigrationError(Exception):
    """数据目录迁移前的检查未通过。"""

    def __init__(self, key: str, **params) -> None:
        super().__init__(key)
        self.key = key
        self.params = params


def detect_system_language() -> str:
    """首次启动时按系统界面语言选择支持的界面语言。"""
    code = ""
    if sys.platform.startswith("win"):
        try:
            import ctypes

            language_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            code = locale.windows_locale.get(language_id, "")
        except Exception:
            code = ""
    if not code:
        try:
            code = locale.getlocale()[0] or ""
        except Exception:
            code = ""
    if not code:
        code = os.environ.get("LC_ALL") or os.environ.get("LANG") or ""

    normalized = str(code).lower().replace("-", "_")
    if normalized.startswith("zh"):
        return "zh_CN"
    if normalized:
        return "en"
    return DEFAULT_LANGUAGE


def default_settings() -> dict:
    return {
        "data_dir": str((BASE_DIR / "data").resolve()),
        "default_media_action": DEFAULT_MEDIA_ACTION,
        "language": detect_system_language(),
    }


def _normalize_settings(raw: dict) -> dict:
    result = default_settings()
    if not isinstance(raw, dict):
        return result

    data_dir = raw.get("data_dir")
    if isinstance(data_dir, str) and data_dir.strip():
        try:
            path = Path(data_dir).expanduser()
            if not path.is_absolute():
                path = BASE_DIR / path
            result["data_dir"] = str(path.resolve())
        except OSError:
            pass

    action = raw.get("default_media_action")
    if action not in MEDIA_ACTIONS:
        action = raw.get(LEGACY_ACTION_KEY)
    if action in MEDIA_ACTIONS:
        result["default_media_action"] = action

    language = raw.get("language")
    if language in LANGUAGES:
        result["language"] = language

    return result


def load_settings() -> dict:
    """读取 settings.json；文件不存在或损坏时返回默认设置。"""
    try:
        with SETTINGS_PATH.open("r", encoding="utf-8") as file:
            raw = json.load(file)
    except (OSError, json.JSONDecodeError):
        return default_settings()
    return _normalize_settings(raw)


def save_settings(data: dict) -> None:
    """把设置写入 settings.json。写入失败会抛出 OSError。"""
    payload = _normalize_settings(data)
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    tmp_path = SETTINGS_PATH.with_name(SETTINGS_PATH.name + ".tmp")

    try:
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_text(text, encoding="utf-8")
        os.replace(tmp_path, SETTINGS_PATH)
    except OSError:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def remove_files(paths: list[Path]) -> None:
    """尽力删除一批文件，用于回滚复制过去的数据。"""
    for path in paths:
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            pass


def migrate_data_dir(old_dir: Path, new_dir: Path) -> list[Path]:
    """把 diary.db 和 audio/、images/、videos/ 复制到新目录。

    返回本次新复制出来的文件路径，便于后续失败时清理。
    原目录不会被修改；复制失败时会清理已经复制的文件。
    """
    old_dir = Path(old_dir).resolve()
    new_dir = Path(new_dir).expanduser().resolve()

    if new_dir == old_dir:
        return []

    if new_dir.is_relative_to(old_dir) or old_dir.is_relative_to(new_dir):
        raise DataMigrationError("data_dir_nested")

    if new_dir.exists() and not new_dir.is_dir():
        raise DataMigrationError("data_dir_not_folder", path=new_dir)

    old_db = old_dir / "diary.db"
    new_db = new_dir / "diary.db"
    if new_db.exists():
        raise DataMigrationError("data_dir_has_database", path=new_dir)

    new_dir.mkdir(parents=True, exist_ok=True)

    folder_files: dict[str, list[Path]] = {}
    for folder_name in MEDIA_FOLDERS:
        old_folder = old_dir / folder_name
        new_folder = new_dir / folder_name
        if new_folder.exists() and not new_folder.is_dir():
            raise DataMigrationError(
                "data_dir_media_not_folder",
                path=new_folder,
                folder=folder_name,
            )
        files = (
            sorted(p for p in old_folder.iterdir() if p.is_file())
            if old_folder.is_dir()
            else []
        )
        if new_folder.exists():
            for source in files:
                if (new_folder / source.name).exists():
                    raise DataMigrationError(
                        "data_dir_media_conflict",
                        name=source.name,
                        folder=folder_name,
                    )
        folder_files[folder_name] = files

    created: list[Path] = []
    try:
        if old_db.is_file():
            shutil.copy2(old_db, new_db)
            created.append(new_db)

        for folder_name, files in folder_files.items():
            if not files:
                continue
            target_folder = new_dir / folder_name
            target_folder.mkdir(parents=True, exist_ok=True)
            for source in files:
                target = target_folder / source.name
                shutil.copy2(source, target)
                created.append(target)
    except OSError:
        remove_files(created)
        raise

    return created
