"""SQLite 数据层：负责建表、插入日记、按日期查询。"""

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
AUDIO_DIR = DATA_DIR / "audio"
DB_PATH = DATA_DIR / "diary.db"


def configure_data_dir(data_dir: str | Path) -> None:
    """切换数据目录，之后的数据库和音频操作都会使用新位置。"""
    global DATA_DIR, AUDIO_DIR, DB_PATH
    DATA_DIR = Path(data_dir).expanduser().resolve()
    AUDIO_DIR = DATA_DIR / "audio"
    DB_PATH = DATA_DIR / "diary.db"


_SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL
        CHECK (date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    created_at TEXT NOT NULL,
    audio_path TEXT,
    transcript TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    CHECK (
        length(trim(transcript)) > 0
        OR length(trim(summary)) > 0
        OR (audio_path IS NOT NULL AND length(trim(audio_path)) > 0)
    )
);

CREATE INDEX IF NOT EXISTS idx_entries_date_created
    ON entries(date, created_at, id);
"""


def _parse_date(date_text: str) -> date:
    """把 YYYY-MM-DD 文本转成 date 对象，格式不合法时抛出 ValueError。"""
    if not isinstance(date_text, str):
        raise ValueError("日期必须是 YYYY-MM-DD 格式的字符串")

    try:
        parsed = datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("日期格式不正确，应为 YYYY-MM-DD") from exc

    # strptime 会接受 2026-1-1 这类写法，这里要求必须是两位月份和日期。
    if parsed.strftime("%Y-%m-%d") != date_text:
        raise ValueError("日期格式不正确，应为 YYYY-MM-DD")

    return parsed


def init_db() -> None:
    """创建 data 目录、data/audio 目录和数据库表。重复调用是安全的。"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(_SCHEMA)
        conn.commit()
    finally:
        conn.close()


def add_entry(
    date_text: str,
    audio_path: str | None,
    transcript: str,
    summary: str,
) -> int:
    """插入一条日记，返回新记录的 id。

    audio_path 保存音频相对于 data 目录的路径，例如 audio/xxx.m4a。
    audio_path、transcript、summary 不能全部为空。
    """
    parsed_date = _parse_date(date_text)
    if parsed_date > date.today():
        raise ValueError("日期不能晚于今天")

    audio_value = (audio_path or "").strip() or None
    transcript_value = (transcript or "").strip()
    summary_value = (summary or "").strip()

    if not audio_value and not transcript_value and not summary_value:
        raise ValueError("音频、转写文字、总结至少填写一项")

    created_at = datetime.now().isoformat(timespec="seconds")

    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.execute(
            """
            INSERT INTO entries (date, created_at, audio_path, transcript, summary)
            VALUES (?, ?, ?, ?, ?)
            """,
            (date_text, created_at, audio_value, transcript_value, summary_value),
        )
        conn.commit()
        return int(cursor.lastrowid)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_entries_by_date(date_text: str) -> list[dict]:
    """按日期查询全部日记，按创建时间从早到晚排序。"""
    _parse_date(date_text)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT id, date, created_at, audio_path, transcript, summary
            FROM entries
            WHERE date = ?
            ORDER BY created_at, id
            """,
            (date_text,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"数据库已初始化：{DB_PATH}")
