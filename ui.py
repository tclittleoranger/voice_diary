"""图形界面：主窗口、首页、存日记页、查日记页、设置页和页面切换。"""

import shutil
import sqlite3
import time
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, ttk

from tkcalendar import Calendar, DateEntry

import db
import settings
from i18n import calendar_locale, translate

AUDIO_PATTERNS = "*.mp3 *.wav *.m4a *.aac *.flac *.ogg *.wma"

# 暖色纸张与墨色的视觉系统。
PAPER = "#F4EFE6"
CARD = "#FFFCF7"
INK = "#24211D"
INK_SOFT = "#4E463D"
MUTED = "#6E6458"
BORDER = "#DED3C4"
BORDER_STRONG = "#C9B9A6"
ACCENT = "#B4532A"
ACCENT_HOVER = "#9C4622"
ACCENT_PRESSED = "#803719"
ACCENT_SOFT = "#F2E1D5"
SUCCESS = "#166534"
WARNING = "#92400E"
ERROR = "#991B1B"

FONT_FAMILY = "Microsoft YaHei UI"
FONT_TITLE = (FONT_FAMILY, 32, "bold")
FONT_PAGE_TITLE = (FONT_FAMILY, 23, "bold")
FONT_SUBTITLE = (FONT_FAMILY, 11)
FONT_BODY = (FONT_FAMILY, 10)
FONT_BODY_BOLD = (FONT_FAMILY, 10, "bold")
FONT_HINT = (FONT_FAMILY, 9)
FONT_TEXT = (FONT_FAMILY, 11)

CALENDAR_COLORS = {
    "background": CARD,
    "foreground": INK,
    "bordercolor": BORDER,
    "borderwidth": 1,
    "headersbackground": INK,
    "headersforeground": PAPER,
    "selectbackground": ACCENT,
    "selectforeground": "#FFFFFF",
    "normalbackground": CARD,
    "normalforeground": INK,
    "weekendbackground": "#FBF4EA",
    "weekendforeground": INK,
    "othermonthbackground": PAPER,
    "othermonthforeground": MUTED,
    "othermonthwebackground": PAPER,
    "othermonthweforeground": MUTED,
    "disabledbackground": "#EFE8DE",
    "disabledforeground": MUTED,
    "disableddaybackground": "#EFE8DE",
    "disableddayforeground": MUTED,
    "disabledselectbackground": "#D8C7B9",
    "disabledselectforeground": "#FFFFFF",
    "showweeknumbers": False,
}


def _is_descendant(widget: tk.Misc | None, ancestor: tk.Misc) -> bool:
    """判断 widget 是否就是 ancestor 或位于 ancestor 内部。"""
    while widget is not None:
        if widget is ancestor:
            return True
        widget = widget.master
    return False


class StableDateEntry(DateEntry):
    """修复 DateEntry 下拉日历点击月份/年份按钮后自动消失的问题。

    tkcalendar 的 DateEntry 会在焦点离开日历时隐藏下拉框。但点击下拉日历里的
    月份、年份按钮时，焦点会先移到按钮上，旧代码把这次焦点变化误判成“离开日历”，
    导致按钮还没起作用，整个下拉日历就先消失了。这里在焦点仍位于下拉日历内部时
    忽略这次 FocusOut，并在按钮点击完成后把焦点还给日历。
    """

    def _on_focus_out_cal(self, event: tk.Event) -> None:
        focused = self.focus_get()
        if _is_descendant(focused, self._calendar):
            self.after_idle(self._restore_calendar_focus)
            return
        super()._on_focus_out_cal(event)

    def _restore_calendar_focus(self) -> None:
        try:
            if (
                self._calendar.winfo_ismapped()
                and _is_descendant(self.focus_get(), self._calendar)
            ):
                self._calendar.focus_set()
        except tk.TclError:
            # 页面已经关闭时，下拉日历可能已经被销毁。
            pass


def copy_audio_to_data(source: Path, date_text: str) -> str:
    """复制音频到 data/audio，返回相对于 data 目录的路径。"""
    audio_dir = db.AUDIO_DIR
    audio_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%H%M%S")
    base_name = f"{date_text}_{timestamp}_{source.stem}"

    counter = 0
    while True:
        extra = f"_{counter}" if counter else ""
        target = audio_dir / f"{base_name}{extra}{source.suffix}"
        if not target.exists():
            break
        counter += 1

    try:
        shutil.copy2(source, target)
    except OSError:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    return target.relative_to(db.DATA_DIR).as_posix()


class VoiceDiaryApp(tk.Tk):
    """主窗口，负责在首页和功能页之间切换。"""

    def __init__(self, app_settings: dict | None = None) -> None:
        if app_settings is None:
            app_settings = {
                "data_dir": str(db.DATA_DIR),
                "default_audio_action": settings.DEFAULT_AUDIO_ACTION,
                "language": settings.DEFAULT_LANGUAGE,
            }
        self.settings = {
            "data_dir": app_settings.get("data_dir", str(db.DATA_DIR)),
            "default_audio_action": app_settings.get(
                "default_audio_action", settings.DEFAULT_AUDIO_ACTION
            ),
            "language": app_settings.get("language", settings.DEFAULT_LANGUAGE),
        }

        super().__init__()
        self.title(self.tr("app_title"))
        self.geometry("840x680")
        self.minsize(780, 600)
        self.configure(bg=PAPER)

        self._setup_styles()

        self.container = ttk.Frame(self, style="App.TFrame")
        self.container.pack(fill="both", expand=True)

        self.current_page: ttk.Frame | None = None
        self._outgoing_page: ttk.Frame | None = None
        self._transition_job: str | None = None
        self._toast: tk.Toplevel | None = None
        self._toast_job: str | None = None
        self.show_home()

    def tr(self, key: str, **kwargs) -> str:
        return translate(self.settings["language"], key, **kwargs)

    @property
    def calendar_locale(self) -> str:
        return calendar_locale(self.settings["language"])

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(".", background=PAPER, foreground=INK, font=FONT_BODY)
        style.configure("TFrame", background=PAPER)
        style.configure("App.TFrame", background=PAPER)
        style.configure("TLabel", background=PAPER, foreground=INK, font=FONT_BODY)
        style.configure("Title.TLabel", font=FONT_TITLE, foreground=INK)
        style.configure("PageTitle.TLabel", font=FONT_PAGE_TITLE, foreground=INK)
        style.configure("Subtitle.TLabel", font=FONT_SUBTITLE, foreground=MUTED)
        style.configure("Field.TLabel", font=FONT_BODY_BOLD, foreground=INK_SOFT)
        style.configure("Value.TLabel", font=FONT_BODY, foreground=INK)
        style.configure("Hint.TLabel", font=FONT_HINT, foreground=MUTED)
        style.configure("Date.TLabel", font=(FONT_FAMILY, 18, "bold"), foreground=ACCENT)
        style.configure("TSeparator", background=BORDER)

        def configure_button(
            name: str,
            *,
            background: str,
            foreground: str,
            border: str,
            active: str,
            pressed: str,
            font=FONT_BODY,
            padding=(12, 7),
            focus: str = ACCENT,
        ) -> None:
            style.configure(
                name,
                background=background,
                foreground=foreground,
                bordercolor=border,
                lightcolor=background,
                darkcolor=border,
                focuscolor=focus,
                font=font,
                padding=padding,
                relief="flat",
            )
            style.map(
                name,
                background=[
                    ("disabled", "#E5DBCF"),
                    ("pressed", pressed),
                    ("active", active),
                ],
                foreground=[("disabled", MUTED)],
                bordercolor=[("disabled", BORDER)],
            )

        configure_button(
            "Primary.TButton",
            background=ACCENT,
            foreground="#FFFFFF",
            border=ACCENT,
            active=ACCENT_HOVER,
            pressed=ACCENT_PRESSED,
            font=(FONT_FAMILY, 11),
            padding=(22, 12),
            focus="#FFFFFF",
        )
        configure_button(
            "Save.TButton",
            background=ACCENT,
            foreground="#FFFFFF",
            border=ACCENT,
            active=ACCENT_HOVER,
            pressed=ACCENT_PRESSED,
            font=(FONT_FAMILY, 11),
            padding=(24, 11),
            focus="#FFFFFF",
        )
        configure_button(
            "SecondaryBig.TButton",
            background=CARD,
            foreground=INK,
            border=BORDER_STRONG,
            active=ACCENT_SOFT,
            pressed="#E8D3C4",
            font=(FONT_FAMILY, 11),
            padding=(20, 12),
        )
        configure_button(
            "GhostBig.TButton",
            background=PAPER,
            foreground=INK_SOFT,
            border=PAPER,
            active=ACCENT_SOFT,
            pressed="#E8D3C4",
            font=(FONT_FAMILY, 11),
            padding=(20, 12),
        )
        configure_button(
            "Small.TButton",
            background=CARD,
            foreground=INK,
            border=BORDER_STRONG,
            active=ACCENT_SOFT,
            pressed="#E8D3C4",
            font=(FONT_FAMILY, 9),
            padding=(12, 7),
        )
        configure_button(
            "Home.TButton",
            background=CARD,
            foreground=INK,
            border=BORDER_STRONG,
            active=ACCENT_SOFT,
            pressed="#E8D3C4",
            font=(FONT_FAMILY, 10),
            padding=(12, 6),
        )
        configure_button(
            "Ghost.TButton",
            background=PAPER,
            foreground=MUTED,
            border=PAPER,
            active=ACCENT_SOFT,
            pressed="#E8D3C4",
            font=(FONT_FAMILY, 9),
            padding=(8, 6),
        )

        style.configure(
            "Audio.TRadiobutton",
            background=PAPER,
            foreground=INK,
            font=FONT_BODY,
            indicatorbackground=CARD,
            indicatorforeground=ACCENT,
            upperbordercolor=BORDER_STRONG,
            lowerbordercolor=BORDER_STRONG,
            focuscolor=ACCENT,
        )
        style.map(
            "Audio.TRadiobutton",
            background=[("active", PAPER)],
            foreground=[("active", ACCENT)],
            indicatorbackground=[("selected", ACCENT_SOFT)],
            indicatorforeground=[("selected", ACCENT)],
        )

        style.configure(
            "DateEntry",
            fieldbackground=CARD,
            foreground=INK,
            background=CARD,
            bordercolor=BORDER_STRONG,
            lightcolor=CARD,
            darkcolor=BORDER_STRONG,
            arrowcolor=ACCENT,
            selectbackground=ACCENT_SOFT,
            selectforeground=INK,
            focuscolor=ACCENT,
            padding=(10, 6),
            relief="flat",
        )
        style.map(
            "DateEntry",
            fieldbackground=[("readonly", CARD), ("disabled", "#EFE8DE")],
            foreground=[("disabled", MUTED)],
            bordercolor=[("focus", ACCENT)],
        )

        style.configure(
            "Vertical.TScrollbar",
            background=BORDER_STRONG,
            troughcolor=PAPER,
            bordercolor=PAPER,
            lightcolor=BORDER_STRONG,
            darkcolor=BORDER_STRONG,
            arrowcolor=INK_SOFT,
            gripcount=0,
        )
        style.map(
            "Vertical.TScrollbar",
            background=[("pressed", ACCENT_PRESSED), ("active", ACCENT)],
        )

    def _finish_transition(self) -> None:
        if self._transition_job is not None:
            try:
                self.after_cancel(self._transition_job)
            except tk.TclError:
                pass
            self._transition_job = None
        if self._outgoing_page is not None:
            try:
                self._outgoing_page.destroy()
            except tk.TclError:
                pass
            self._outgoing_page = None
        if self.current_page is not None:
            try:
                self.current_page.place_configure(x=0, y=0)
            except tk.TclError:
                pass

    def _switch_to(self, page: ttk.Frame, direction: int = 1) -> None:
        """切换页面；forward 从右滑入，back 从左侧滑回。"""
        self._finish_transition()
        old_page = self.current_page
        self.current_page = page
        page.place(x=0, y=0, relwidth=1, relheight=1)

        if old_page is None:
            return

        width = self.container.winfo_width()
        if width <= 1:
            old_page.destroy()
            return

        direction = 1 if direction >= 0 else -1
        self._outgoing_page = old_page
        distance = max(26, min(58, width // 18))
        start = time.perf_counter()
        duration = 0.22

        old_page.place(x=0, y=0, relwidth=1, relheight=1)
        page.place(x=direction * distance, y=0, relwidth=1, relheight=1)
        page.lift()

        def animate() -> None:
            if self.current_page is not page or self._outgoing_page is not old_page:
                return
            progress = min(1.0, (time.perf_counter() - start) / duration)
            eased = 1 - (1 - progress) ** 3
            try:
                page.place_configure(x=round(direction * distance * (1 - eased)))
                old_page.place_configure(
                    x=-round(direction * distance * 0.32 * eased)
                )
            except tk.TclError:
                self._transition_job = None
                self._outgoing_page = None
                return
            if progress >= 1.0:
                self._finish_transition()
                return
            self._transition_job = self.after(16, animate)

        self._transition_job = self.after(1, animate)

    def show_home(self) -> None:
        self._switch_to(HomePage(self.container, self), direction=-1)

    def show_write_page(self) -> None:
        self._switch_to(WritePage(self.container, self))

    def show_view_page(self) -> None:
        self._switch_to(ViewPage(self.container, self))

    def show_settings_page(self) -> None:
        self._switch_to(SettingsPage(self.container, self))

    def _dismiss_toast(self) -> None:
        """立即移除当前提示并取消它的定时任务。"""
        if self._toast_job is not None:
            try:
                self.after_cancel(self._toast_job)
            except tk.TclError:
                pass
            self._toast_job = None
        if self._toast is not None:
            try:
                self._toast.destroy()
            except tk.TclError:
                pass
            self._toast = None

    def show_toast(
        self,
        message: str,
        kind: str = "success",
        hold_ms: int | None = None,
        fade_ms: int = 800,
    ) -> None:
        """在窗口右下角显示一条无边框提示，滑入后停留并渐隐消失。"""
        colors = {
            "success": SUCCESS,
            "warning": WARNING,
            "error": ERROR,
        }
        durations = {
            "success": 2200,
            "warning": 3600,
            "error": 4800,
        }
        background = colors.get(kind, colors["success"])
        if hold_ms is None:
            hold_ms = durations.get(kind, durations["success"])

        self._dismiss_toast()

        toast = tk.Toplevel(self)
        toast.withdraw()
        toast.overrideredirect(True)
        toast.transient(self)
        try:
            toast.attributes("-alpha", 0.0)
        except tk.TclError:
            pass

        label = tk.Label(
            toast,
            text=message,
            bg=background,
            fg="#FFFFFF",
            font=FONT_BODY,
            padx=20,
            pady=12,
            justify="left",
            wraplength=420,
        )
        label.pack()

        toast.update_idletasks()
        margin = 24
        x = self.winfo_rootx() + self.winfo_width() - toast.winfo_reqwidth() - margin
        y = self.winfo_rooty() + self.winfo_height() - toast.winfo_reqheight() - margin
        x = max(0, min(x, self.winfo_screenwidth() - toast.winfo_reqwidth()))
        y = max(0, min(y, self.winfo_screenheight() - toast.winfo_reqheight()))

        # 从下方 14px 处滑入并逐渐显现。
        toast.geometry(f"+{x}+{y + 14}")
        toast.deiconify()
        toast.lift()

        self._toast = toast
        self._toast_job = self.after(
            10,
            lambda: self._animate_toast_in(
                toast, x, y, hold_ms, fade_ms, time.perf_counter()
            ),
        )

    def _animate_toast_in(
        self,
        toast: tk.Toplevel,
        x: int,
        y: int,
        hold_ms: int,
        fade_ms: int,
        start: float,
    ) -> None:
        if self._toast is not toast:
            return

        progress = min(1.0, (time.perf_counter() - start) / 0.16)
        eased = 1 - (1 - progress) ** 3
        try:
            toast.attributes("-alpha", eased)
            toast.geometry(f"+{x}+{y + round((1 - eased) * 14)}")
        except tk.TclError:
            self._toast = None
            self._toast_job = None
            return

        if progress >= 1.0:
            self._toast_job = self.after(
                hold_ms,
                lambda: self._fade_toast(toast, fade_ms, 16, 1),
            )
            return

        self._toast_job = self.after(
            14,
            lambda: self._animate_toast_in(toast, x, y, hold_ms, fade_ms, start),
        )

    def _fade_toast(
        self,
        toast: tk.Toplevel,
        fade_ms: int,
        steps: int,
        step: int,
    ) -> None:
        if self._toast is not toast:
            return

        alpha = max(0.0, 1.0 - step / steps)
        try:
            toast.attributes("-alpha", alpha)
        except tk.TclError:
            self._toast = None
            self._toast_job = None
            return

        if step >= steps:
            self._dismiss_toast()
            return

        interval = max(10, fade_ms // steps)
        self._toast_job = self.after(
            interval,
            lambda: self._fade_toast(toast, fade_ms, steps, step + 1),
        )


class HomePage(ttk.Frame):
    """首页：显示标题和三个入口按钮。"""

    def __init__(self, parent: tk.Misc, app: VoiceDiaryApp) -> None:
        super().__init__(parent, padding=(32, 32))
        self.app = app

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        center = ttk.Frame(self)
        center.grid(row=0, column=0)

        accent = tk.Frame(center, bg=ACCENT, width=44, height=3)
        accent.pack(pady=(0, 22))

        ttk.Label(center, text=self.app.tr("app_title"), style="Title.TLabel").pack()
        ttk.Label(
            center,
            text=self.app.tr("home_subtitle"),
            style="Subtitle.TLabel",
        ).pack(pady=(10, 38))

        ttk.Button(
            center,
            text=self.app.tr("btn_write"),
            style="Primary.TButton",
            command=self.app.show_write_page,
        ).pack(fill="x", pady=(0, 12))

        ttk.Button(
            center,
            text=self.app.tr("btn_view"),
            style="SecondaryBig.TButton",
            command=self.app.show_view_page,
        ).pack(fill="x", pady=(0, 12))

        ttk.Button(
            center,
            text=self.app.tr("btn_settings"),
            style="GhostBig.TButton",
            command=self.app.show_settings_page,
        ).pack(fill="x")


class WritePage(ttk.Frame):
    """存日记页：选择日期和音频，填写文字并保存。"""

    def __init__(self, parent: tk.Misc, app: VoiceDiaryApp) -> None:
        super().__init__(parent, padding=(36, 26))
        self.app = app
        self.audio_source: Path | None = None
        self.audio_name = tk.StringVar(master=self, value=self.app.tr("audio_none"))
        self.audio_action = tk.StringVar(
            master=self,
            value=self.app.settings.get(
                "default_audio_action", settings.DEFAULT_AUDIO_ACTION
            ),
        )

        self._build()

    def _build(self) -> None:
        header = ttk.Frame(self)
        header.pack(fill="x")
        ttk.Button(
            header,
            text=self.app.tr("btn_home"),
            style="Home.TButton",
            command=self.app.show_home,
        ).pack(side="left")

        ttk.Label(self, text=self.app.tr("write_title"), style="PageTitle.TLabel").pack(
            anchor="w", pady=(12, 20)
        )

        form = ttk.Frame(self)
        form.pack(fill="both", expand=True)
        form.columnconfigure(1, weight=1)
        form.rowconfigure(2, weight=1)
        form.rowconfigure(3, weight=1)

        # 日期
        ttk.Label(form, text=self.app.tr("label_date"), style="Field.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 16), pady=(0, 8)
        )
        date_row = ttk.Frame(form)
        date_row.grid(row=0, column=1, sticky="w", pady=(0, 8))

        self.date_entry = StableDateEntry(
            date_row,
            date_pattern="yyyy-mm-dd",
            maxdate=date.today(),
            locale=self.app.calendar_locale,
            width=14,
            font=FONT_BODY,
            **CALENDAR_COLORS,
        )
        self.date_entry.pack(side="left")
        self.date_entry.set_date(date.today())
        ttk.Label(
            date_row,
            text=self.app.tr("hint_date"),
            style="Hint.TLabel",
        ).pack(side="left", padx=(12, 0))

        # 音频
        ttk.Label(form, text=self.app.tr("label_audio"), style="Field.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 16), pady=(6, 10)
        )
        audio_row = ttk.Frame(form)
        audio_row.grid(row=1, column=1, sticky="ew", pady=(6, 10))
        audio_row.columnconfigure(0, weight=1)

        ttk.Label(
            audio_row,
            textvariable=self.audio_name,
            style="Value.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Button(
            audio_row,
            text=self.app.tr("btn_choose_audio"),
            style="Small.TButton",
            command=self._choose_audio,
        ).grid(row=0, column=1, padx=(10, 0))
        ttk.Button(
            audio_row,
            text=self.app.tr("btn_clear_audio"),
            style="Ghost.TButton",
            command=self._clear_audio,
        ).grid(row=0, column=2, padx=(6, 0))

        action_row = ttk.Frame(audio_row)
        action_row.grid(row=1, column=0, columnspan=3, sticky="w", pady=(10, 0))
        ttk.Label(
            action_row,
            text=self.app.tr("label_audio_action"),
            style="Hint.TLabel",
        ).pack(side="left")
        ttk.Radiobutton(
            action_row,
            text=self.app.tr("radio_copy"),
            variable=self.audio_action,
            value="copy",
            style="Audio.TRadiobutton",
        ).pack(side="left", padx=(8, 0))
        ttk.Radiobutton(
            action_row,
            text=self.app.tr("radio_move"),
            variable=self.audio_action,
            value="move",
            style="Audio.TRadiobutton",
        ).pack(side="left", padx=(14, 0))

        # 转写文字
        ttk.Label(form, text=self.app.tr("label_transcript"), style="Field.TLabel").grid(
            row=2, column=0, sticky="nw", padx=(0, 16), pady=(10, 0)
        )
        self.transcript_text = tk.Text(
            form,
            width=50,
            height=5,
            wrap="word",
            font=FONT_TEXT,
            undo=True,
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            bg=CARD,
            fg=INK,
            insertbackground=ACCENT,
            selectbackground=ACCENT_SOFT,
            selectforeground=INK,
            padx=14,
            pady=10,
        )
        self.transcript_text.grid(row=2, column=1, sticky="nsew", pady=(10, 0))

        # 今日总结
        ttk.Label(form, text=self.app.tr("label_summary"), style="Field.TLabel").grid(
            row=3, column=0, sticky="nw", padx=(0, 16), pady=(16, 0)
        )
        self.summary_text = tk.Text(
            form,
            width=50,
            height=5,
            wrap="word",
            font=FONT_TEXT,
            undo=True,
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            bg=CARD,
            fg=INK,
            insertbackground=ACCENT,
            selectbackground=ACCENT_SOFT,
            selectforeground=INK,
            padx=14,
            pady=10,
        )
        self.summary_text.grid(row=3, column=1, sticky="nsew", pady=(16, 0))

        footer = ttk.Frame(self)
        footer.pack(fill="x", pady=(18, 0))
        ttk.Label(
            footer,
            text=self.app.tr("footer_write_hint"),
            style="Hint.TLabel",
        ).pack(side="left")
        ttk.Button(
            footer,
            text=self.app.tr("btn_save"),
            style="Save.TButton",
            command=self._save,
        ).pack(side="right")

    def _choose_audio(self) -> None:
        selected = filedialog.askopenfilename(
            parent=self,
            title=self.app.tr("dialog_choose_audio_title"),
            filetypes=(
                (self.app.tr("audio_files_filter"), AUDIO_PATTERNS),
                (self.app.tr("all_files_filter"), "*.*"),
            ),
        )
        if not selected:
            return
        self.audio_source = Path(selected)
        self.audio_name.set(self.audio_source.name)

    def _clear_audio(self) -> None:
        self.audio_source = None
        self.audio_name.set(self.app.tr("audio_none"))

    def _save(self) -> None:
        # 读取输入框里的文本，避免输入了未来日期却悄悄使用日历里选中的日期。
        date_input = self.date_entry.get().strip()
        try:
            selected_date = datetime.strptime(date_input, "%Y-%m-%d").date()
        except ValueError:
            self.app.show_toast(
                self.app.tr("warn_date_format"),
                kind="warning",
            )
            return

        if selected_date.strftime("%Y-%m-%d") != date_input:
            self.app.show_toast(
                self.app.tr("warn_date_format"),
                kind="warning",
            )
            return

        if selected_date > date.today():
            self.app.show_toast(
                self.app.tr("warn_date_future"),
                kind="warning",
            )
            return

        date_text = selected_date.isoformat()
        transcript = self.transcript_text.get("1.0", "end-1c").strip()
        summary = self.summary_text.get("1.0", "end-1c").strip()

        if self.audio_source is None and not transcript and not summary:
            self.app.show_toast(
                self.app.tr("warn_empty_content"),
                kind="warning",
            )
            return

        original_audio = self.audio_source
        move_original = (
            original_audio is not None
            and self.audio_action.get() == "move"
        )
        copied_audio_path: str | None = None
        try:
            if original_audio is not None:
                copied_audio_path = copy_audio_to_data(
                    original_audio, date_text
                )
            db.add_entry(date_text, copied_audio_path, transcript, summary)
        except (OSError, sqlite3.Error, ValueError) as exc:
            # 音频已经复制但数据库写入失败时，删除这次复制的文件。
            # 此时原始音频还没有被删除，所以“移动”失败也不会丢失文件。
            if copied_audio_path is not None:
                try:
                    (db.DATA_DIR / copied_audio_path).unlink(missing_ok=True)
                except OSError:
                    pass
            self.app.show_toast(
                self.app.tr("error_save_entry", error=exc),
                kind="error",
            )
            return

        if move_original and original_audio is not None:
            # 先复制并写入数据库，成功后才删除原文件。
            # 这样中途失败时，原音频仍然保留。
            try:
                original_audio.unlink()
            except OSError as exc:
                self.app.show_toast(
                    self.app.tr(
                        "warn_original_not_deleted",
                        error=exc,
                        path=original_audio,
                    ),
                    kind="warning",
                )
            else:
                self.app.show_toast(
                    self.app.tr("msg_saved_moved"),
                    kind="success",
                )
        else:
            self.app.show_toast(
                self.app.tr("msg_saved"),
                kind="success",
            )

        self._clear_form()

    def _clear_form(self) -> None:
        """保存成功后清空内容，但保留当前日期，方便同一天继续写。"""
        self.audio_source = None
        self.audio_name.set(self.app.tr("audio_none"))
        self.transcript_text.delete("1.0", "end")
        self.summary_text.delete("1.0", "end")
        self.transcript_text.focus_set()


class ViewPage(ttk.Frame):
    """查日记页：选择日期，显示当天全部日记。"""

    def __init__(self, parent: tk.Misc, app: VoiceDiaryApp) -> None:
        super().__init__(parent, padding=(36, 26))
        self.app = app
        self.selected_date = date.today()

        self._build()
        self._show_date(self.selected_date)

    def _build(self) -> None:
        header = ttk.Frame(self)
        header.pack(fill="x")
        ttk.Button(
            header,
            text=self.app.tr("btn_home"),
            style="Home.TButton",
            command=self.app.show_home,
        ).pack(side="left")

        ttk.Label(self, text=self.app.tr("view_title"), style="PageTitle.TLabel").pack(
            anchor="w", pady=(12, 18)
        )

        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 18))

        calendar_card = tk.Frame(
            top,
            bg=CARD,
            highlightthickness=1,
            highlightbackground=BORDER,
            bd=0,
            padx=4,
            pady=4,
        )
        calendar_card.pack(side="left")

        self.calendar = Calendar(
            calendar_card,
            selectmode="day",
            date_pattern="yyyy-mm-dd",
            locale=self.app.calendar_locale,
            firstweekday="monday",
            font=FONT_BODY,
            **{**CALENDAR_COLORS, "borderwidth": 0},
        )
        self.calendar.pack()
        self.calendar.selection_set(self.selected_date)
        self.calendar.bind("<<CalendarSelected>>", self._on_calendar_selected)

        info = ttk.Frame(top)
        info.pack(side="left", fill="both", expand=True, padx=(26, 0), pady=(6, 0))
        ttk.Label(
            info,
            text=self.app.tr("view_select_hint"),
            style="Field.TLabel",
        ).pack(anchor="w")

        self.date_title = ttk.Label(info, text="", style="Date.TLabel")
        self.date_title.pack(anchor="w", pady=(8, 12))

        ttk.Label(
            info,
            text=self.app.tr("view_hint"),
            style="Hint.TLabel",
            justify="left",
            wraplength=370,
        ).pack(anchor="w")

        list_frame = ttk.Frame(self)
        list_frame.pack(fill="both", expand=True)
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.entries_text = tk.Text(
            list_frame,
            width=50,
            height=10,
            wrap="word",
            font=FONT_BODY,
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=BORDER,
            bg=CARD,
            fg=INK,
            selectbackground=ACCENT_SOFT,
            selectforeground=INK,
            padx=22,
            pady=18,
            state="disabled",
            cursor="arrow",
        )
        self.entries_text.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.entries_text.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.entries_text.configure(yscrollcommand=scrollbar.set)

        self.entries_text.tag_configure(
            "entry_title",
            font=(FONT_FAMILY, 11, "bold"),
            foreground=INK,
            spacing1=2,
            spacing3=4,
        )
        self.entries_text.tag_configure(
            "meta",
            font=(FONT_FAMILY, 9),
            foreground=MUTED,
        )
        self.entries_text.tag_configure(
            "field",
            font=FONT_BODY_BOLD,
            foreground=ACCENT,
            spacing1=8,
        )
        self.entries_text.tag_configure(
            "body",
            font=FONT_BODY,
            foreground=INK,
            spacing1=2,
        )
        self.entries_text.tag_configure("muted", foreground=MUTED)
        self.entries_text.tag_configure(
            "separator",
            foreground=BORDER_STRONG,
            justify="center",
        )
        self.entries_text.tag_configure(
            "empty",
            font=(FONT_FAMILY, 11),
            foreground=MUTED,
            justify="center",
            spacing1=48,
        )

    def _on_calendar_selected(self, event: tk.Event) -> None:
        try:
            selected_date = self.calendar.selection_get()
        except ValueError:
            return
        self._show_date(selected_date)

    def _show_date(self, selected_date: date) -> None:
        self.selected_date = selected_date
        date_text = selected_date.isoformat()

        try:
            rows = db.get_entries_by_date(date_text)
        except (sqlite3.Error, ValueError) as exc:
            self.date_title.configure(
                text=self.app.tr("view_read_failed_date", date=date_text)
            )
            self._render_entries(
                [], self.app.tr("view_load_failed_text")
            )
            self.app.show_toast(
                self.app.tr("view_load_failed_message", error=exc),
                kind="error",
            )
            return

        self.date_title.configure(
            text=self.app.tr("view_count", date=date_text, count=len(rows))
        )
        self._render_entries(rows)

    def _render_entries(
        self,
        rows: list[dict],
        empty_message: str | None = None,
    ) -> None:
        self.entries_text.configure(state="normal")
        self.entries_text.delete("1.0", "end")

        if not rows:
            self.entries_text.insert(
                "end",
                empty_message if empty_message is not None else self.app.tr("view_empty"),
                "empty",
            )
        else:
            for index, row in enumerate(rows, start=1):
                if index > 1:
                    self.entries_text.insert("end", "\n\n", "body")
                    self.entries_text.insert(
                        "end", "─" * 56 + "\n\n", "separator"
                    )

                self.entries_text.insert(
                    "end",
                    self.app.tr("entry_title", index=index),
                    "entry_title",
                )
                created_at = (row["created_at"] or "").replace("T", " ")
                self.entries_text.insert(
                    "end",
                    self.app.tr("entry_created_at", created_at=created_at),
                    "meta",
                )

                self.entries_text.insert(
                    "end", self.app.tr("field_audio"), "field"
                )
                if row["audio_path"]:
                    self.entries_text.insert(
                        "end", f"{row['audio_path']}\n", "body"
                    )
                else:
                    self.entries_text.insert(
                        "end", self.app.tr("value_no_audio"), "muted"
                    )

                self.entries_text.insert(
                    "end", self.app.tr("field_transcript"), "field"
                )
                if row["transcript"]:
                    self.entries_text.insert(
                        "end", f"{row['transcript']}\n", "body"
                    )
                else:
                    self.entries_text.insert(
                        "end", self.app.tr("value_empty"), "muted"
                    )

                self.entries_text.insert(
                    "end", self.app.tr("field_summary"), "field"
                )
                if row["summary"]:
                    self.entries_text.insert(
                        "end", f"{row['summary']}\n", "body"
                    )
                else:
                    self.entries_text.insert(
                        "end", self.app.tr("value_empty"), "muted"
                    )

        self.entries_text.configure(state="disabled")
        self.entries_text.yview_moveto(0.0)


class SettingsPage(ttk.Frame):
    """设置页：文件存储位置、默认音频处理方式、语言。"""

    def __init__(self, parent: tk.Misc, app: VoiceDiaryApp) -> None:
        super().__init__(parent, padding=(36, 26))
        self.app = app
        self.data_dir_var = tk.StringVar(
            master=self, value=self.app.settings["data_dir"]
        )
        self.audio_action_var = tk.StringVar(
            master=self,
            value=self.app.settings.get(
                "default_audio_action", settings.DEFAULT_AUDIO_ACTION
            ),
        )
        self.language_var = tk.StringVar(
            master=self,
            value=self.app.settings.get("language", settings.DEFAULT_LANGUAGE),
        )

        self._build()

    def _build(self) -> None:
        header = ttk.Frame(self)
        header.pack(fill="x")
        self.home_button = ttk.Button(
            header,
            text=self.app.tr("btn_home"),
            style="Home.TButton",
            command=self.app.show_home,
        )
        self.home_button.pack(side="left")

        self.title_label = ttk.Label(
            self,
            text=self.app.tr("settings_title"),
            style="PageTitle.TLabel",
        )
        self.title_label.pack(anchor="w", pady=(12, 20))

        form = ttk.Frame(self)
        form.pack(fill="both", expand=True)
        form.columnconfigure(0, weight=1)

        # 文件存储位置
        self.location_label = ttk.Label(
            form,
            text=self.app.tr("settings_location_label"),
            style="Field.TLabel",
        )
        self.location_label.grid(row=0, column=0, sticky="w")

        location_row = ttk.Frame(form)
        location_row.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        location_row.columnconfigure(0, weight=1)
        self.location_value_label = ttk.Label(
            location_row,
            textvariable=self.data_dir_var,
            style="Value.TLabel",
            justify="left",
            wraplength=560,
        )
        self.location_value_label.grid(row=0, column=0, sticky="w")
        self.choose_folder_button = ttk.Button(
            location_row,
            text=self.app.tr("btn_choose_folder"),
            style="Small.TButton",
            command=self._choose_data_dir,
        )
        self.choose_folder_button.grid(row=0, column=1, sticky="e", padx=(10, 0))

        self.location_hint = ttk.Label(
            form,
            text=self.app.tr("settings_location_hint"),
            style="Hint.TLabel",
            justify="left",
            wraplength=700,
        )
        self.location_hint.grid(row=2, column=0, sticky="w", pady=(8, 24))

        # 默认音频处理方式
        self.audio_label = ttk.Label(
            form,
            text=self.app.tr("settings_audio_label"),
            style="Field.TLabel",
        )
        self.audio_label.grid(row=3, column=0, sticky="w")

        audio_row = ttk.Frame(form)
        audio_row.grid(row=4, column=0, sticky="w", pady=(8, 24))
        self.copy_radio = ttk.Radiobutton(
            audio_row,
            text=self.app.tr("radio_copy"),
            variable=self.audio_action_var,
            value="copy",
            style="Audio.TRadiobutton",
            command=self._on_setting_changed,
        )
        self.copy_radio.pack(side="left")
        self.move_radio = ttk.Radiobutton(
            audio_row,
            text=self.app.tr("radio_move"),
            variable=self.audio_action_var,
            value="move",
            style="Audio.TRadiobutton",
            command=self._on_setting_changed,
        )
        self.move_radio.pack(side="left", padx=(18, 0))

        # 语言
        self.language_label = ttk.Label(
            form,
            text=self.app.tr("settings_language_label"),
            style="Field.TLabel",
        )
        self.language_label.grid(row=5, column=0, sticky="w")

        language_row = ttk.Frame(form)
        language_row.grid(row=6, column=0, sticky="w", pady=(8, 0))
        self.zh_radio = ttk.Radiobutton(
            language_row,
            text=self.app.tr("language_zh"),
            variable=self.language_var,
            value="zh_CN",
            style="Audio.TRadiobutton",
            command=self._on_setting_changed,
        )
        self.zh_radio.pack(side="left")
        self.en_radio = ttk.Radiobutton(
            language_row,
            text=self.app.tr("language_en"),
            variable=self.language_var,
            value="en",
            style="Audio.TRadiobutton",
            command=self._on_setting_changed,
        )
        self.en_radio.pack(side="left", padx=(18, 0))

        self.auto_save_hint = ttk.Label(
            self,
            text=self.app.tr("settings_auto_save_hint"),
            style="Hint.TLabel",
        )
        self.auto_save_hint.pack(anchor="w", pady=(24, 0))

    def _retranslate(self) -> None:
        """语言改变时只更新当前页面上的文字，不重建整个页面。"""
        self.home_button.configure(text=self.app.tr("btn_home"))
        self.title_label.configure(text=self.app.tr("settings_title"))
        self.location_label.configure(text=self.app.tr("settings_location_label"))
        self.choose_folder_button.configure(text=self.app.tr("btn_choose_folder"))
        self.location_hint.configure(text=self.app.tr("settings_location_hint"))
        self.audio_label.configure(text=self.app.tr("settings_audio_label"))
        self.copy_radio.configure(text=self.app.tr("radio_copy"))
        self.move_radio.configure(text=self.app.tr("radio_move"))
        self.language_label.configure(text=self.app.tr("settings_language_label"))
        self.zh_radio.configure(text=self.app.tr("language_zh"))
        self.en_radio.configure(text=self.app.tr("language_en"))
        self.auto_save_hint.configure(text=self.app.tr("settings_auto_save_hint"))

    def _restore_choice_vars(self) -> None:
        """保存失败时，把控件恢复成当前已经生效的设置值。"""
        self.data_dir_var.set(str(db.DATA_DIR))
        self.audio_action_var.set(
            self.app.settings.get(
                "default_audio_action", settings.DEFAULT_AUDIO_ACTION
            )
        )
        self.language_var.set(
            self.app.settings.get("language", settings.DEFAULT_LANGUAGE)
        )

    def _on_setting_changed(self) -> None:
        """单选按钮变化后立即保存设置。"""
        self._save_settings()

    def _choose_data_dir(self) -> None:
        selected = filedialog.askdirectory(
            parent=self,
            title=self.app.tr("dialog_choose_data_dir_title"),
            initialdir=self.data_dir_var.get(),
        )
        if not selected:
            return
        self.data_dir_var.set(str(Path(selected).resolve()))
        self._save_settings()

    def _save_settings(self) -> None:
        new_dir = Path(self.data_dir_var.get()).expanduser().resolve()
        new_action = self.audio_action_var.get()
        new_language = self.language_var.get()
        old_dir = db.DATA_DIR
        old_language = self.app.settings.get(
            "language", settings.DEFAULT_LANGUAGE
        )
        changed_location = new_dir != old_dir
        created_files: list[Path] = []

        if changed_location:
            try:
                created_files = settings.migrate_data_dir(old_dir, new_dir)
            except settings.DataMigrationError as exc:
                self._restore_choice_vars()
                self.app.show_toast(
                    self.app.tr(exc.key, **exc.params),
                    kind="warning",
                )
                return
            except OSError as exc:
                self._restore_choice_vars()
                self.app.show_toast(
                    self.app.tr("error_copy_data_failed", error=exc),
                    kind="error",
                )
                return

            try:
                db.configure_data_dir(new_dir)
                db.init_db()
            except (OSError, sqlite3.Error) as exc:
                db.configure_data_dir(old_dir)
                settings.remove_files(created_files)
                self._restore_choice_vars()
                self.app.show_toast(
                    self.app.tr("error_enable_location_failed", error=exc),
                    kind="error",
                )
                return

        new_settings = dict(self.app.settings)
        new_settings.update(
            {
                "data_dir": str(new_dir),
                "default_audio_action": new_action,
                "language": new_language,
            }
        )

        try:
            settings.save_settings(new_settings)
        except OSError as exc:
            if changed_location:
                db.configure_data_dir(old_dir)
                settings.remove_files(created_files)
                message = self.app.tr(
                    "error_save_settings_failed_restored", error=exc
                )
            else:
                message = self.app.tr("error_save_settings_failed", error=exc)
            self._restore_choice_vars()
            self.app.show_toast(message, kind="error")
            return

        self.app.settings.update(new_settings)

        # 只更新需要变化的界面文字，不销毁重建设置页，避免窗口闪烁。
        if new_language != old_language:
            self.app.title(self.app.tr("app_title"))
            self._retranslate()

        if changed_location:
            self.app.show_toast(self.app.tr("toast_data_location_changed"))
        else:
            self.app.show_toast(self.app.tr("toast_settings_saved"))
