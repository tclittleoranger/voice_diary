"""SQLite 数据层：日记、媒体附件、数据库迁移和关键字查询。"""

import mimetypes
import sqlite3
import sys
from datetime import date, datetime
from pathlib import Path

# 直接运行源码时，数据放在项目目录；打包成 exe 后，数据放在 exe 旁边。
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "diary.db"
MEDIA_KINDS = ("audio", "image", "video")
MEDIA_FOLDER_NAMES = {
    "audio": "audio",
    "image": "images",
    "video": "videos",
}

# 兼容旧的单音频代码：AUDIO_DIR 仍然指向原来的 audio 目录。
AUDIO_DIR = DATA_DIR / "audio"
IMAGE_DIR = DATA_DIR / "images"
VIDEO_DIR = DATA_DIR / "videos"
MEDIA_DIRS = {
    "audio": AUDIO_DIR,
    "image": IMAGE_DIR,
    "video": VIDEO_DIR,
}

SCHEMA_VERSION = 2


def configure_data_dir(data_dir: str | Path) -> None:
    """切换数据目录，之后的数据库和媒体操作都会使用新位置。"""
    global DATA_DIR, DB_PATH, AUDIO_DIR, IMAGE_DIR, VIDEO_DIR, MEDIA_DIRS
    DATA_DIR = Path(data_dir).expanduser().resolve()
    DB_PATH = DATA_DIR / "diary.db"
    AUDIO_DIR = DATA_DIR / "audio"
    IMAGE_DIR = DATA_DIR / "images"
    VIDEO_DIR = DATA_DIR / "videos"
    MEDIA_DIRS = {
        "audio": AUDIO_DIR,
        "image": IMAGE_DIR,
        "video": VIDEO_DIR,
    }


_ENTRY_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL
        CHECK (date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    created_at TEXT NOT NULL,
    transcript TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT ''
);
"""

_MEDIA_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS media (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('audio', 'image', 'video')),
    path TEXT NOT NULL,
    original_name TEXT NOT NULL DEFAULT '',
    mime TEXT NOT NULL DEFAULT '',
    size INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
"""

_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_entries_date_created
    ON entries(date, created_at, id);
CREATE INDEX IF NOT EXISTS idx_media_entry
    ON media(entry_id, id);
"""

_FULL_SCHEMA = _ENTRY_TABLE_SQL + _MEDIA_TABLE_SQL + _INDEX_SQL


def _connect():
    conn = sqlite3.connect(DB_PATH, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _table_columns(conn, table_name: str) -> set[str]:
    return {
        row["name"]
        for row in conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    }


def _table_exists(conn, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def _migrate_v1_to_v2(conn) -> None:
    """把旧版 entries.audio_path 迁移到 media 表。

    迁移在事务里执行；失败会回滚，不会留下半成品。
    """
    if not _table_exists(conn, "entries"):
        conn.executescript(_FULL_SCHEMA)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        return

    columns = _table_columns(conn, "entries")
    if "audio_path" not in columns:
        conn.executescript(_FULL_SCHEMA)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        return

    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("BEGIN")
    try:
        conn.execute("ALTER TABLE entries RENAME TO entries_legacy")
        conn.execute(_ENTRY_TABLE_SQL)
        conn.execute(
            """
            INSERT INTO entries (id, date, created_at, transcript, summary)
            SELECT id, date, created_at, transcript, summary
            FROM entries_legacy
            """
        )
        conn.execute(_MEDIA_TABLE_SQL)

        legacy_rows = conn.execute(
            """
            SELECT id, audio_path, created_at
            FROM entries_legacy
            WHERE audio_path IS NOT NULL AND length(trim(audio_path)) > 0
            """
        ).fetchall()
        for row in legacy_rows:
            relative = row["audio_path"].strip()
            media_file = DATA_DIR / relative
            try:
                size = media_file.stat().st_size if media_file.is_file() else 0
            except OSError:
                size = 0
            mime = mimetypes.guess_type(relative)[0] or ""
            conn.execute(
                """
                INSERT INTO media
                    (entry_id, kind, path, original_name, mime, size, created_at)
                VALUES (?, 'audio', ?, ?, ?, ?, ?)
                """,
                (
                    row["id"],
                    relative,
                    Path(relative).name,
                    mime,
                    size,
                    row["created_at"],
                ),
            )

        conn.execute("DROP TABLE entries_legacy")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_entries_date_created "
            "ON entries(date, created_at, id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_media_entry ON media(entry_id, id)"
        )
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def init_db() -> None:
    """创建数据目录、媒体子目录和数据库；旧数据库会自动迁移。"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for folder in MEDIA_DIRS.values():
        folder.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH, isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if not _table_exists(conn, "entries"):
            conn.executescript(_FULL_SCHEMA)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        elif version < SCHEMA_VERSION:
            _migrate_v1_to_v2(conn)
        else:
            # 补齐可能缺失的表和索引。
            conn.executescript(_FULL_SCHEMA)
    finally:
        conn.close()


def _parse_date(date_text: str) -> date:
    """把 YYYY-MM-DD 文本转成 date 对象，格式不合法时抛出 ValueError。"""
    if not isinstance(date_text, str):
        raise ValueError("日期必须是 YYYY-MM-DD 格式的字符串")

    try:
        parsed = datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("日期格式不正确，应为 YYYY-MM-DD") from exc

    if parsed.strftime("%Y-%m-%d") != date_text:
        raise ValueError("日期格式不正确，应为 YYYY-MM-DD")

    return parsed


def add_entry(
    date_text: str,
    transcript: str,
    summary: str,
    media_items: list[dict] | None = None,
) -> int:
    """插入一条日记及其媒体记录，返回新日记的 id。

    media_items 中每一项包含 kind、path，以及可选的 original_name、mime、size。
    """
    parsed_date = _parse_date(date_text)
    if parsed_date > date.today():
        raise ValueError("日期不能晚于今天")

    transcript_value = (transcript or "").strip()
    summary_value = (summary or "").strip()
    cleaned_media: list[dict] = []
    for item in media_items or []:
        kind = str(item.get("kind") or "")
        relative = str(item.get("path") or "").strip()
        if kind not in MEDIA_KINDS or not relative:
            raise ValueError("媒体记录不完整")
        cleaned_media.append(
            {
                "kind": kind,
                "path": relative,
                "original_name": str(
                    item.get("original_name") or Path(relative).name
                ),
                "mime": str(item.get("mime") or ""),
                "size": int(item.get("size") or 0),
            }
        )

    if not cleaned_media and not transcript_value and not summary_value:
        raise ValueError("请至少选择一个媒体文件、填写转写文字或填写总结")

    created_at = datetime.now().isoformat(timespec="seconds")
    conn = _connect()
    try:
        conn.execute("BEGIN")
        cursor = conn.execute(
            """
            INSERT INTO entries (date, created_at, transcript, summary)
            VALUES (?, ?, ?, ?)
            """,
            (date_text, created_at, transcript_value, summary_value),
        )
        entry_id = int(cursor.lastrowid)
        for item in cleaned_media:
            conn.execute(
                """
                INSERT INTO media
                    (entry_id, kind, path, original_name, mime, size, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry_id,
                    item["kind"],
                    item["path"],
                    item["original_name"],
                    item["mime"],
                    item["size"],
                    created_at,
                ),
            )
        conn.execute("COMMIT")
        return entry_id
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def get_entries_by_date(date_text: str) -> list[dict]:
    """按日期查询全部日记（含媒体列表），按创建时间从早到晚排序。"""
    _parse_date(date_text)

    conn = _connect()
    try:
        rows = conn.execute(
            """
            SELECT id, date, created_at, transcript, summary
            FROM entries
            WHERE date = ?
            ORDER BY created_at, id
            """,
            (date_text,),
        ).fetchall()
        entries = [dict(row) for row in rows]
        for entry in entries:
            entry["media"] = []
        if not entries:
            return entries

        ids = [entry["id"] for entry in entries]
        placeholders = ",".join("?" for _ in ids)
        media_rows = conn.execute(
            f"""
            SELECT id, entry_id, kind, path, original_name, mime, size, created_at
            FROM media
            WHERE entry_id IN ({placeholders})
            ORDER BY id
            """,
            ids,
        ).fetchall()
        by_entry = {entry["id"]: entry for entry in entries}
        for row in media_rows:
            media = dict(row)
            by_entry[media["entry_id"]]["media"].append(media)
        return entries
    finally:
        conn.close()


def search_entries(keyword: str) -> list[dict]:
    """在转写文字和总结中做子串搜索，按日期从新到旧返回日记。"""
    keyword = (keyword or "").strip()
    if not keyword:
        return []

    escaped = (
        keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    )
    pattern = f"%{escaped}%"
    conn = _connect()
    try:
        rows = conn.execute(
            r"""
            SELECT id, date, created_at, transcript, summary
            FROM entries
            WHERE transcript LIKE ? ESCAPE '\'
               OR summary LIKE ? ESCAPE '\'
            ORDER BY date DESC, created_at DESC, id DESC
            """,
            (pattern, pattern),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"数据库已初始化：{DB_PATH}")
