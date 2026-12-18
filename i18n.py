"""界面文案翻译。当前支持简体中文和英文。"""

DEFAULT_LANGUAGE = "zh_CN"
SUPPORTED_LANGUAGES = ("zh_CN", "en")
CALENDAR_LOCALES = {
    "zh_CN": "zh_CN",
    "en": "en_US",
}

TRANSLATIONS = {
    "zh_CN": {
        "app_title": "语音日记本",
        "home_subtitle": "用声音记下今天，再用文字留住它",
        "btn_write": "写日记 / 存日记",
        "btn_view": "查日记",
        "btn_settings": "设置",
        "btn_home": "返回首页",
        "btn_save": "保存",
        "btn_choose_audio": "选择音频文件",
        "btn_clear_audio": "清除选择",
        "btn_choose_folder": "选择文件夹",
        "write_title": "写日记 / 存日记",
        "label_date": "日期",
        "hint_date": "默认今天，不能选择未来日期",
        "label_audio": "音频文件",
        "audio_none": "未选择音频文件",
        "label_audio_action": "音频处理：",
        "radio_copy": "复制（保留原文件）",
        "radio_move": "移动（保存成功后删除原文件）",
        "label_transcript": "录音转出的文字",
        "label_summary": "今日日记总结",
        "footer_write_hint": "音频、转写文字、总结至少填写一项。",
        "dialog_choose_audio_title": "选择录音文件",
        "audio_files_filter": "音频文件",
        "all_files_filter": "所有文件",
        "title_date_invalid": "日期无效",
        "warn_date_format": "日期格式不正确，应为 YYYY-MM-DD，例如 2026-12-18。",
        "warn_date_future": "日期不能晚于今天。",
        "title_empty_content": "内容为空",
        "warn_empty_content": "请至少选择音频、填写转写文字或填写总结。",
        "title_save_failed": "保存失败",
        "error_save_entry": "保存日记时出错：\n{error}",
        "title_original_not_deleted": "原音频未删除",
        "warn_original_not_deleted": (
            "日记已经保存，但原音频文件没有删除成功：\n"
            "{error}\n\n原文件仍在：\n{path}"
        ),
        "title_save_success": "保存成功",
        "msg_saved": "日记已保存。",
        "msg_saved_moved": "日记已保存，原音频文件已移动到 data/audio/。",
        "view_title": "查日记",
        "view_select_hint": "选择日期查看当天日记",
        "view_count": "{date} · 共 {count} 条",
        "view_read_failed_date": "{date} · 读取失败",
        "view_hint": (
            "点击日历上的日期，下面会显示当天的全部日记。\n"
            "同一天的多条记录按创建时间从早到晚排列。"
        ),
        "view_empty": "这一天还没有日记",
        "view_load_failed_title": "读取失败",
        "view_load_failed_message": "读取日记时出错：\n{error}",
        "view_load_failed_text": "读取日记失败，请稍后重试。",
        "entry_title": "第 {index} 条",
        "entry_created_at": "    创建时间：{created_at}\n",
        "field_audio": "音频：",
        "field_transcript": "转写文字：\n",
        "field_summary": "总结：\n",
        "value_no_audio": "（未选择音频）\n",
        "value_empty": "（未填写）\n",
        "settings_title": "设置",
        "settings_location_label": "文件存储位置",
        "settings_location_hint": (
            "diary.db 和 audio/ 会保存在这里。更改位置时会复制现有数据，"
            "旧位置的文件会保留。"
        ),
        "settings_audio_label": "默认音频处理方式",
        "settings_language_label": "语言",
        "settings_auto_save_hint": "修改后会自动保存。",
        "language_zh": "简体中文",
        "language_en": "English",
        "dialog_choose_data_dir_title": "选择文件存储位置",
        "toast_settings_saved": "设置已保存",
        "toast_data_location_changed": "设置已保存，存储位置已更改（旧位置文件仍保留）",
        "title_cannot_change_location": "无法更改存储位置",
        "title_change_location_failed": "更改存储位置失败",
        "error_copy_data_failed": "复制数据失败，原数据仍保留在原位置：\n{error}",
        "error_enable_location_failed": (
            "新位置初始化失败，已恢复原来的存储位置：\n{error}"
        ),
        "title_save_settings_failed": "保存设置失败",
        "error_save_settings_failed": "保存设置时出错：\n{error}",
        "error_save_settings_failed_restored": (
            "保存设置失败，已恢复原来的存储位置：\n{error}"
        ),
        "data_dir_nested": (
            "新位置不能在当前数据目录内部，当前数据目录也不能在新位置内部。"
        ),
        "data_dir_not_folder": "所选路径不是文件夹：\n{path}",
        "data_dir_has_database": "目标文件夹中已经存在 diary.db，请换一个文件夹。",
        "data_dir_audio_not_folder": (
            "目标文件夹中的 audio 已存在，但不是文件夹：\n{path}"
        ),
        "data_dir_audio_conflict": "目标文件夹的 audio 中已存在同名文件：\n{name}",
        "startup_failed_title": "启动失败",
        "db_init_failed_message": "无法初始化数据库：\n{error}",
        "missing_dependency_title": "缺少依赖",
        "missing_dependency_message": (
            "缺少 tkcalendar，请先在项目目录执行：\n"
            "python -m pip install -r requirements.txt"
        ),
    },
    "en": {
        "app_title": "Voice Diary",
        "home_subtitle": "Capture today in your voice, keep it in words",
        "btn_write": "Write / Save Entry",
        "btn_view": "Browse Entries",
        "btn_settings": "Settings",
        "btn_home": "Back to Home",
        "btn_save": "Save",
        "btn_choose_audio": "Choose Audio",
        "btn_clear_audio": "Clear",
        "btn_choose_folder": "Choose Folder",
        "write_title": "Write / Save Entry",
        "label_date": "Date",
        "hint_date": "Today by default; future dates are not allowed",
        "label_audio": "Audio",
        "audio_none": "No audio selected",
        "label_audio_action": "Audio handling:",
        "radio_copy": "Copy (keep original file)",
        "radio_move": "Move (delete original after saving)",
        "label_transcript": "Transcript",
        "label_summary": "Daily summary",
        "footer_write_hint": "Provide at least one of audio, transcript, or summary.",
        "dialog_choose_audio_title": "Choose an audio file",
        "audio_files_filter": "Audio files",
        "all_files_filter": "All files",
        "title_date_invalid": "Invalid date",
        "warn_date_format": "Use the YYYY-MM-DD format, for example 2026-12-18.",
        "warn_date_future": "The date cannot be later than today.",
        "title_empty_content": "Nothing to save",
        "warn_empty_content": "Choose an audio file or enter a transcript or summary.",
        "title_save_failed": "Save failed",
        "error_save_entry": "Could not save the entry:\n{error}",
        "title_original_not_deleted": "Original audio not deleted",
        "warn_original_not_deleted": (
            "The entry was saved, but the original audio file could not be deleted:\n"
            "{error}\n\nOriginal file is still at:\n{path}"
        ),
        "title_save_success": "Saved",
        "msg_saved": "Entry saved.",
        "msg_saved_moved": (
            "Entry saved. The original audio file was moved to data/audio/."
        ),
        "view_title": "Browse Entries",
        "view_select_hint": "Select a date to view its entries",
        "view_count": "{date} · Entries: {count}",
        "view_read_failed_date": "{date} · failed to load",
        "view_hint": (
            "Click a date on the calendar; all entries for that day appear below.\n"
            "Entries are sorted from earliest to latest."
        ),
        "view_empty": "No entries for this day",
        "view_load_failed_title": "Load failed",
        "view_load_failed_message": "Could not load entries:\n{error}",
        "view_load_failed_text": "Could not load entries. Please try again.",
        "entry_title": "Entry {index}",
        "entry_created_at": "    Created: {created_at}\n",
        "field_audio": "Audio: ",
        "field_transcript": "Transcript:\n",
        "field_summary": "Summary:\n",
        "value_no_audio": "(no audio)\n",
        "value_empty": "(empty)\n",
        "settings_title": "Settings",
        "settings_location_label": "File storage location",
        "settings_location_hint": (
            "diary.db and audio/ are stored here. Changing the location copies "
            "existing data; files in the old location remain."
        ),
        "settings_audio_label": "Default audio handling",
        "settings_language_label": "Language",
        "settings_auto_save_hint": "Changes are saved automatically.",
        "language_zh": "简体中文",
        "language_en": "English",
        "dialog_choose_data_dir_title": "Choose a data storage folder",
        "toast_settings_saved": "Settings saved",
        "toast_data_location_changed": (
            "Settings saved. Storage location changed; old files remain in the old folder."
        ),
        "title_cannot_change_location": "Cannot change storage location",
        "title_change_location_failed": "Could not change storage location",
        "error_copy_data_failed": (
            "Could not copy the data. The original data remains at the old "
            "location:\n{error}"
        ),
        "error_enable_location_failed": (
            "Could not initialize the new location. The previous storage "
            "location has been restored:\n{error}"
        ),
        "title_save_settings_failed": "Could not save settings",
        "error_save_settings_failed": "Could not save settings:\n{error}",
        "error_save_settings_failed_restored": (
            "Could not save settings. The previous storage location has been "
            "restored:\n{error}"
        ),
        "data_dir_nested": (
            "The new location cannot be inside the current data folder, and the "
            "current data folder cannot be inside the new location."
        ),
        "data_dir_not_folder": "The selected path is not a folder:\n{path}",
        "data_dir_has_database": (
            "The target folder already contains a diary.db. Please choose another folder."
        ),
        "data_dir_audio_not_folder": (
            "An item named audio already exists in the target folder, but it is "
            "not a folder:\n{path}"
        ),
        "data_dir_audio_conflict": (
            "A file with the same name already exists in the target audio "
            "folder:\n{name}"
        ),
        "startup_failed_title": "Startup failed",
        "db_init_failed_message": "Could not initialize the database:\n{error}",
        "missing_dependency_title": "Missing dependency",
        "missing_dependency_message": (
            "tkcalendar is missing. Run this in the project folder:\n"
            "python -m pip install -r requirements.txt"
        ),
    },
}


def translate(language: str, key: str, **kwargs) -> str:
    """按语言取文案，支持 {name} 形式的占位符。"""
    table = TRANSLATIONS.get(language, TRANSLATIONS[DEFAULT_LANGUAGE])
    template = table.get(key, TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key))
    if kwargs:
        return template.format(**kwargs)
    return template


def calendar_locale(language: str) -> str:
    return CALENDAR_LOCALES.get(language, CALENDAR_LOCALES[DEFAULT_LANGUAGE])
