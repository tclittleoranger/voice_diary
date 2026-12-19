"""界面文案翻译。当前支持简体中文和英文。"""

DEFAULT_LANGUAGE = "zh_CN"
SUPPORTED_LANGUAGES = ("zh_CN", "en")
CALENDAR_LOCALES = {
    "zh_CN": "zh_CN",
    "en": "en_US",
}

TRANSLATIONS = {
    "zh_CN": {
        "app_title": "多功能日记本",
        "home_subtitle": "记录声音、影像和文字，留住每一天",
        "btn_write": "写日记 / 存日记",
        "btn_view": "查日记",
        "btn_search": "搜索日记",
        "btn_settings": "设置",
        "btn_home": "返回首页",
        "btn_save": "保存",
        "btn_play": "播放",
        "btn_pause": "暂停",
        "btn_loading": "加载中…",
        "btn_choose_audio": "选择音频文件",
        "btn_choose_media": "选择文件",
        "btn_clear_audio": "清除选择",
        "btn_clear_media": "清除选择",
        "btn_choose_folder": "选择文件夹",
        "write_title": "写日记 / 存日记",
        "label_date": "日期",
        "hint_date": "默认今天，不能选择未来日期",
        "label_audio": "音频文件",
        "label_media": "媒体文件",
        "audio_none": "未选择音频文件",
        "media_none": "未选择文件",
        "label_audio_action": "音频处理：",
        "label_media_action": "文件处理：",
        "radio_copy": "复制（保留原文件）",
        "radio_move": "移动（保存成功后删除原文件）",
        "label_transcript": "转写文字",
        "label_summary": "今日日记总结",
        "footer_write_hint": "媒体文件、转写文字、总结至少填写一项。",
        "dialog_choose_audio_title": "选择录音文件",
        "dialog_choose_media_title": "选择媒体文件",
        "audio_files_filter": "音频文件",
        "image_files_filter": "图片文件",
        "video_files_filter": "视频文件",
        "media_files_filter": "媒体文件",
        "all_files_filter": "所有文件",
        "warn_unsupported_media": "以下文件类型不受支持，已跳过：{names}",
        "media_kind_audio": "音频",
        "media_kind_image": "照片",
        "media_kind_video": "视频",
        "title_date_invalid": "日期无效",
        "warn_date_format": "日期格式不正确，应为 YYYY-MM-DD，例如 2026-12-18。",
        "warn_date_future": "日期不能晚于今天。",
        "title_empty_content": "内容为空",
        "warn_empty_content": "请至少选择媒体文件、填写转写文字或填写总结。",
        "title_save_failed": "保存失败",
        "error_save_entry": "保存日记时出错：\n{error}",
        "title_original_not_deleted": "原始文件未删除",
        "warn_original_not_deleted": (
            "日记已经保存，但原始文件没有删除成功：\n"
            "{error}\n\n原文件仍在：\n{path}"
        ),
        "title_save_success": "保存成功",
        "msg_saved": "日记已保存。",
        "msg_saved_moved": "日记已保存，原始文件已移动到对应的媒体目录。",
        "view_title": "查日记",
        "view_select_hint": "选择日期查看当天日记",
        "view_count": "{date} · 共 {count} 条",
        "view_read_failed_date": "{date} · 读取失败",
        "view_hint": (
            "点击日历上的日期，右侧会显示当天的全部日记。\n"
            "同一天的多条记录按创建时间从早到晚排列。"
        ),
        "view_empty": "这一天还没有日记",
        "view_load_failed_title": "读取失败",
        "view_load_failed_message": "读取日记时出错：\n{error}",
        "view_load_failed_text": "读取日记失败，请稍后重试。",
        "player_title": "录音回放",
        "entry_audio_option": "第 {index} 条 · {name}",
        "error_audio_playback": (
            "无法播放这段录音，请确认文件没有损坏、格式受支持，"
            "并且系统有可用的音频输出设备。"
        ),
        "entry_title": "第 {index} 条",
        "entry_created_at": "    创建时间：{created_at}\n",
        "field_audio": "音频：",
        "field_image": "照片：",
        "field_video": "视频：",
        "field_media": "媒体文件：",
        "field_transcript": "转写文字：\n",
        "field_summary": "总结：\n",
        "value_no_audio": "（未选择音频）\n",
        "value_empty": "（未填写）\n",
        "media_missing": "（文件不存在）",
        "media_play": "点击播放",
        "media_view_image": "点击查看照片",
        "media_open_video": "点击用系统播放器打开",
        "media_preview_unavailable": "（无法生成预览）",
        "value_no_media": "（无媒体文件）\n",
        "warn_media_missing": "文件不存在：\n{path}",
        "error_open_media": "无法打开文件：\n{error}",
        "error_view_image": "无法查看图片：\n{error}",
        "image_viewer_open_external": "用系统程序打开",
        "btn_close": "关闭",
        "search_title": "搜索日记",
        "search_select_hint": "搜索转写文字和总结",
        "search_label": "关键字",
        "btn_search_action": "搜索",
        "search_hint": "在转写文字和总结中查找关键字，点击结果查看当天的日记。",
        "warn_search_empty": "请输入要搜索的关键字。",
        "search_no_results": "没有找到包含“{keyword}”的日记。",
        "search_results_count": "找到 {count} 条包含“{keyword}”的日记",
        "search_result_view": "查看这一天的日记",
        "search_field_transcript": "转写文字",
        "search_field_summary": "总结",
        "search_failed_message": "搜索日记时出错：\n{error}",
        "settings_title": "设置",
        "settings_location_label": "文件存储位置",
        "settings_location_hint": (
            "diary.db 和 audio/、images/、videos/ 会保存在这里。"
            "更改位置时会复制现有数据，旧位置的文件会保留。"
        ),
        "settings_audio_label": "默认音频处理方式",
        "settings_media_label": "默认文件处理方式",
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
        "data_dir_media_not_folder": (
            "目标文件夹中的 {folder} 已存在，但不是文件夹：\n{path}"
        ),
        "data_dir_media_conflict": (
            "目标文件夹的 {folder} 中已存在同名文件：\n{name}"
        ),
        "startup_failed_title": "启动失败",
        "db_init_failed_message": "无法初始化数据库：\n{error}",
        "missing_dependency_title": "缺少依赖",
        "missing_dependency_message": (
            "缺少 tkcalendar，请先在项目目录执行：\n"
            "python -m pip install -r requirements.txt"
        ),
        "missing_audio_dependency_message": (
            "缺少媒体处理依赖，请先在项目目录执行：\n"
            "python -m pip install -r requirements.txt"
        ),
    },
    "en": {
        "app_title": "MultiDiary",
        "home_subtitle": "Keep your voice, images, and words for every day",
        "btn_write": "Write / Save Entry",
        "btn_view": "Browse Entries",
        "btn_search": "Search Entries",
        "btn_settings": "Settings",
        "btn_home": "Back to Home",
        "btn_save": "Save",
        "btn_play": "Play",
        "btn_pause": "Pause",
        "btn_loading": "Loading…",
        "btn_choose_audio": "Choose Audio",
        "btn_choose_media": "Choose Files",
        "btn_clear_audio": "Clear",
        "btn_clear_media": "Clear",
        "btn_choose_folder": "Choose Folder",
        "write_title": "Write / Save Entry",
        "label_date": "Date",
        "hint_date": "Today by default; future dates are not allowed",
        "label_audio": "Audio",
        "label_media": "Media files",
        "audio_none": "No audio selected",
        "media_none": "No files selected",
        "label_audio_action": "Audio handling:",
        "label_media_action": "File handling:",
        "radio_copy": "Copy (keep original file)",
        "radio_move": "Move (delete original after saving)",
        "label_transcript": "Transcript",
        "label_summary": "Daily summary",
        "footer_write_hint": "Add a media file or enter a transcript or summary.",
        "dialog_choose_audio_title": "Choose an audio file",
        "dialog_choose_media_title": "Choose media files",
        "audio_files_filter": "Audio files",
        "image_files_filter": "Image files",
        "video_files_filter": "Video files",
        "media_files_filter": "Media files",
        "all_files_filter": "All files",
        "warn_unsupported_media": "Skipped unsupported file types: {names}",
        "media_kind_audio": "Audio",
        "media_kind_image": "Photo",
        "media_kind_video": "Video",
        "title_date_invalid": "Invalid date",
        "warn_date_format": "Use the YYYY-MM-DD format, for example 2026-12-18.",
        "warn_date_future": "The date cannot be later than today.",
        "title_empty_content": "Nothing to save",
        "warn_empty_content": "Choose a media file or enter a transcript or summary.",
        "title_save_failed": "Save failed",
        "error_save_entry": "Could not save the entry:\n{error}",
        "title_original_not_deleted": "Original file not deleted",
        "warn_original_not_deleted": (
            "The entry was saved, but the original file could not be deleted:\n"
            "{error}\n\nOriginal file is still at:\n{path}"
        ),
        "title_save_success": "Saved",
        "msg_saved": "Entry saved.",
        "msg_saved_moved": (
            "Entry saved. The original files were moved to the media folders."
        ),
        "view_title": "Browse Entries",
        "view_select_hint": "Select a date to view its entries",
        "view_count": "{date} · Entries: {count}",
        "view_read_failed_date": "{date} · failed to load",
        "view_hint": (
            "Click a date on the calendar; all entries for that day appear on the right.\n"
            "Entries are sorted from earliest to latest."
        ),
        "view_empty": "No entries for this day",
        "view_load_failed_title": "Load failed",
        "view_load_failed_message": "Could not load entries:\n{error}",
        "view_load_failed_text": "Could not load entries. Please try again.",
        "player_title": "Audio playback",
        "entry_audio_option": "Entry {index} · {name}",
        "error_audio_playback": (
            "Could not play this recording. Check that the file is not damaged, "
            "the format is supported, and an audio output device is available."
        ),
        "entry_title": "Entry {index}",
        "entry_created_at": "    Created: {created_at}\n",
        "field_audio": "Audio: ",
        "field_image": "Photo: ",
        "field_video": "Video: ",
        "field_media": "Media files: ",
        "field_transcript": "Transcript:\n",
        "field_summary": "Summary:\n",
        "value_no_audio": "(no audio)\n",
        "value_empty": "(empty)\n",
        "media_missing": "(file missing)",
        "media_play": "Click to play",
        "media_view_image": "Click to view photo",
        "media_open_video": "Click to open in system player",
        "media_preview_unavailable": "(preview unavailable)",
        "value_no_media": "(no media)\n",
        "warn_media_missing": "File not found:\n{path}",
        "error_open_media": "Could not open file:\n{error}",
        "error_view_image": "Could not view image:\n{error}",
        "image_viewer_open_external": "Open with system app",
        "btn_close": "Close",
        "search_title": "Search Entries",
        "search_select_hint": "Search transcripts and summaries",
        "search_label": "Keyword",
        "btn_search_action": "Search",
        "search_hint": "Search keywords in transcripts and summaries. Click a result to view that day's entries.",
        "warn_search_empty": "Enter a keyword to search.",
        "search_no_results": "No entries contain “{keyword}”.",
        "search_results_count": "Found {count} entries containing “{keyword}”",
        "search_result_view": "View this day's entries",
        "search_field_transcript": "Transcript",
        "search_field_summary": "Summary",
        "search_failed_message": "Could not search entries:\n{error}",
        "settings_title": "Settings",
        "settings_location_label": "File storage location",
        "settings_location_hint": (
            "diary.db and audio/, images/, videos/ are stored here. Changing the "
            "location copies existing data; files in the old location remain."
        ),
        "settings_audio_label": "Default audio handling",
        "settings_media_label": "Default file handling",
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
        "data_dir_media_not_folder": (
            "An item named {folder} already exists in the target folder, but it "
            "is not a folder:\n{path}"
        ),
        "data_dir_media_conflict": (
            "A file with the same name already exists in the target {folder} "
            "folder:\n{name}"
        ),
        "startup_failed_title": "Startup failed",
        "db_init_failed_message": "Could not initialize the database:\n{error}",
        "missing_dependency_title": "Missing dependency",
        "missing_dependency_message": (
            "tkcalendar is missing. Run this in the project folder:\n"
            "python -m pip install -r requirements.txt"
        ),
        "missing_audio_dependency_message": (
            "Media dependencies are missing. Run this in the project folder:\n"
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
