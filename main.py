"""程序入口：读取设置、检查依赖、初始化数据库，然后启动桌面界面。"""

import sqlite3
import tkinter as tk
from tkinter import messagebox

import db
import settings
import single_instance
from i18n import translate


def _show_error(title: str, message: str) -> None:
    """在主窗口创建之前，用临时窗口显示启动错误。"""
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(title, message)
    root.destroy()


def main() -> None:
    if not single_instance.acquire_single_instance():
        # 已经有实例在运行：恢复已有窗口并让当前进程退出。
        single_instance.activate_existing_window()
        return

    app_settings = settings.load_settings()
    language = app_settings["language"]

    try:
        from ui import MultiDiaryApp
    except ModuleNotFoundError as exc:
        if exc.name in {"tkcalendar", "babel"}:
            _show_error(
                translate(language, "missing_dependency_title"),
                translate(language, "missing_dependency_message"),
            )
            return
        if exc.name in {"av", "numpy", "sounddevice", "cffi", "PIL"}:
            _show_error(
                translate(language, "missing_dependency_title"),
                translate(language, "missing_audio_dependency_message"),
            )
            return
        raise

    try:
        db.configure_data_dir(app_settings["data_dir"])
        db.init_db()
    except (OSError, sqlite3.Error) as exc:
        _show_error(
            translate(language, "startup_failed_title"),
            translate(language, "db_init_failed_message", error=exc),
        )
        return

    app = MultiDiaryApp(app_settings)
    app.mainloop()


if __name__ == "__main__":
    main()
