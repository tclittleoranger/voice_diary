"""图形界面：主窗口、首页、存日记页、查日记页、设置页和页面切换。"""

import sqlite3
import sys
import time
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, ttk

from PIL import Image, ImageOps, ImageTk
from tkcalendar import Calendar, DateEntry

import db
import media_service
import search
import settings
from audio_player import AudioPlayer
from i18n import calendar_locale, translate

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


def _resource_path(relative_path: str) -> Path:
    """源码运行时从项目目录读取资源，打包后从 PyInstaller 临时目录读取。"""
    if getattr(sys, "frozen", False):
        base_dir = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    else:
        base_dir = Path(__file__).resolve().parent
    return base_dir / relative_path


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


class MultiDiaryApp(tk.Tk):
    """主窗口，负责在首页和功能页之间切换。"""

    def __init__(self, app_settings: dict | None = None) -> None:
        if app_settings is None:
            app_settings = {
                "data_dir": str(db.DATA_DIR),
                "default_media_action": settings.DEFAULT_MEDIA_ACTION,
                "language": settings.detect_system_language(),
            }
        self.settings = {
            "data_dir": app_settings.get("data_dir", str(db.DATA_DIR)),
            "default_media_action": app_settings.get(
                "default_media_action", settings.DEFAULT_MEDIA_ACTION
            ),
            "language": app_settings.get(
                "language", settings.detect_system_language()
            ),
        }

        super().__init__()
        self.title(self.tr("app_title"))
        self.geometry("1000x700")
        self.minsize(900, 640)
        self.configure(bg=PAPER)
        self._apply_window_icon()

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

    def _apply_window_icon(self) -> None:
        png_path = _resource_path("assets/app.png")
        ico_path = _resource_path("assets/app.ico")
        if png_path.is_file():
            try:
                image = tk.PhotoImage(master=self, file=str(png_path))
                self.iconphoto(True, image)
                self._window_icon_image = image
            except tk.TclError:
                pass
        if ico_path.is_file():
            try:
                self.iconbitmap(str(ico_path))
            except tk.TclError:
                pass
            try:
                self.iconbitmap(default=str(ico_path))
            except tk.TclError:
                pass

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
        configure_button(
            "Play.TButton",
            background=ACCENT,
            foreground="#FFFFFF",
            border=ACCENT,
            active=ACCENT_HOVER,
            pressed=ACCENT_PRESSED,
            font=(FONT_FAMILY, 10),
            padding=(18, 8),
            focus="#FFFFFF",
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

        style.configure(
            "TEntry",
            fieldbackground=CARD,
            foreground=INK,
            bordercolor=BORDER_STRONG,
            lightcolor=CARD,
            darkcolor=BORDER_STRONG,
            padding=(8, 6),
        )
        style.map(
            "TEntry",
            fieldbackground=[("disabled", "#EFE8DE")],
            foreground=[("disabled", MUTED)],
            bordercolor=[("focus", ACCENT)],
            lightcolor=[("focus", ACCENT)],
            darkcolor=[("focus", ACCENT)],
        )

        style.configure(
            "TCombobox",
            fieldbackground=CARD,
            background=CARD,
            foreground=INK,
            arrowcolor=ACCENT,
            bordercolor=BORDER_STRONG,
            lightcolor=CARD,
            darkcolor=BORDER_STRONG,
            selectbackground=ACCENT_SOFT,
            selectforeground=INK,
            padding=(8, 6),
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", CARD), ("disabled", "#EFE8DE")],
            foreground=[("readonly", INK), ("disabled", MUTED)],
            selectbackground=[("readonly", ACCENT_SOFT)],
            selectforeground=[("readonly", INK)],
            arrowcolor=[("disabled", MUTED)],
        )

        style.configure(
            "Playback.Horizontal.TScale",
            background=ACCENT,
            troughcolor=BORDER,
            bordercolor=BORDER,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            sliderlength=18,
        )
        style.map(
            "Playback.Horizontal.TScale",
            background=[("active", ACCENT_HOVER)],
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

    def show_view_page(self, selected_date: str | None = None) -> None:
        initial_date = None
        if selected_date:
            try:
                initial_date = datetime.strptime(selected_date, "%Y-%m-%d").date()
            except ValueError:
                initial_date = None
        self._switch_to(ViewPage(self.container, self, initial_date=initial_date))

    def show_search_page(self) -> None:
        self._switch_to(SearchPage(self.container, self))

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

    def __init__(self, parent: tk.Misc, app: MultiDiaryApp) -> None:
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
    """存日记页：选择日期和媒体文件，填写文字并保存。"""

    def __init__(self, parent: tk.Misc, app: MultiDiaryApp) -> None:
        super().__init__(parent, padding=(36, 26))
        self.app = app
        self.media_sources: list[Path] = []
        self.media_action = tk.StringVar(
            master=self,
            value=self.app.settings.get(
                "default_media_action", settings.DEFAULT_MEDIA_ACTION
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

        # 媒体文件
        ttk.Label(form, text=self.app.tr("label_media"), style="Field.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 16), pady=(6, 10)
        )
        media_row = ttk.Frame(form)
        media_row.grid(row=1, column=1, sticky="ew", pady=(6, 10))
        media_row.columnconfigure(0, weight=1)

        self.media_listbox = tk.Listbox(
            media_row,
            height=3,
            width=50,
            bg=CARD,
            fg=INK,
            font=FONT_BODY,
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            selectbackground=ACCENT_SOFT,
            selectforeground=INK,
            activestyle="none",
            exportselection=False,
        )
        self.media_listbox.grid(row=0, column=0, sticky="ew")
        self.media_scrollbar = ttk.Scrollbar(
            media_row, orient="vertical", command=self.media_listbox.yview
        )
        self.media_scrollbar.grid(row=0, column=1, sticky="ns")
        self.media_listbox.configure(yscrollcommand=self.media_scrollbar.set)

        media_buttons = ttk.Frame(media_row)
        media_buttons.grid(row=0, column=2, sticky="n", padx=(10, 0))
        ttk.Button(
            media_buttons,
            text=self.app.tr("btn_choose_media"),
            style="Small.TButton",
            command=self._choose_media,
        ).pack(fill="x")
        ttk.Button(
            media_buttons,
            text=self.app.tr("btn_clear_media"),
            style="Ghost.TButton",
            command=self._clear_media,
        ).pack(fill="x", pady=(6, 0))

        action_row = ttk.Frame(media_row)
        action_row.grid(row=1, column=0, columnspan=3, sticky="w", pady=(8, 0))
        ttk.Label(
            action_row,
            text=self.app.tr("label_media_action"),
            style="Hint.TLabel",
        ).pack(side="left")
        ttk.Radiobutton(
            action_row,
            text=self.app.tr("radio_copy"),
            variable=self.media_action,
            value="copy",
            style="Audio.TRadiobutton",
        ).pack(side="left", padx=(8, 0))
        ttk.Radiobutton(
            action_row,
            text=self.app.tr("radio_move"),
            variable=self.media_action,
            value="move",
            style="Audio.TRadiobutton",
        ).pack(side="left", padx=(14, 0))
        self._refresh_media_listbox()

        # 转写文字
        ttk.Label(form, text=self.app.tr("label_transcript"), style="Field.TLabel").grid(
            row=2, column=0, sticky="nw", padx=(0, 16), pady=(10, 0)
        )
        self.transcript_text = tk.Text(
            form,
            width=50,
            height=4,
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
            height=4,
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

    def _refresh_media_listbox(self) -> None:
        self.media_listbox.delete(0, tk.END)
        if not self.media_sources:
            self.media_listbox.insert(tk.END, self.app.tr("media_none"))
            self.media_listbox.itemconfigure(0, foreground=MUTED)
            self.media_scrollbar.grid_remove()
            return
        for source in self.media_sources:
            kind = media_service.detect_kind(source)
            label = self.app.tr(f"media_kind_{kind}") if kind else "File"
            self.media_listbox.insert(tk.END, f"{label} · {source.name}")
        if len(self.media_sources) > 3:
            self.media_scrollbar.grid()
        else:
            self.media_scrollbar.grid_remove()

    def _choose_media(self) -> None:
        selected = filedialog.askopenfilenames(
            parent=self,
            title=self.app.tr("dialog_choose_media_title"),
            filetypes=(
                (self.app.tr("media_files_filter"), media_service.MEDIA_PATTERNS),
                (self.app.tr("audio_files_filter"), media_service.AUDIO_PATTERNS),
                (self.app.tr("image_files_filter"), media_service.IMAGE_PATTERNS),
                (self.app.tr("video_files_filter"), media_service.VIDEO_PATTERNS),
                (self.app.tr("all_files_filter"), "*.*"),
            ),
        )
        if not selected:
            return
        existing = {path.resolve() for path in self.media_sources}
        skipped = []
        for item in selected:
            path = Path(item)
            kind = media_service.detect_kind(path)
            if kind is None:
                skipped.append(path.name)
                continue
            try:
                key = path.resolve()
            except OSError:
                key = path
            if key in existing:
                continue
            self.media_sources.append(path)
            existing.add(key)
        self._refresh_media_listbox()
        if skipped:
            self.app.show_toast(
                self.app.tr(
                    "warn_unsupported_media",
                    names=", ".join(skipped),
                ),
                kind="warning",
            )

    def _clear_media(self) -> None:
        self.media_sources = []
        self._refresh_media_listbox()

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

        if not self.media_sources and not transcript and not summary:
            self.app.show_toast(
                self.app.tr("warn_empty_content"),
                kind="warning",
            )
            return

        move_original = bool(self.media_sources) and self.media_action.get() == "move"
        imported_paths: list[Path] = []
        media_items: list[dict] = []
        try:
            for source in self.media_sources:
                kind = media_service.detect_kind(source)
                if kind is None:
                    raise ValueError(source.name)
                item = media_service.store_media(source, date_text, kind)
                media_items.append(item)
                imported_paths.append(db.DATA_DIR / item["path"])
            db.add_entry(date_text, transcript, summary, media_items)
        except (OSError, sqlite3.Error, ValueError) as exc:
            # 已经复制但数据库还没写入成功时，清理这次复制的文件。
            for imported in imported_paths:
                try:
                    imported.unlink(missing_ok=True)
                except OSError:
                    pass
            self.app.show_toast(
                self.app.tr("error_save_entry", error=exc),
                kind="error",
            )
            return

        if move_original:
            # 先复制并写入数据库，成功后才删除原文件。
            failed: tuple[Path, OSError] | None = None
            for source in self.media_sources:
                try:
                    source.unlink()
                except OSError as exc:
                    if failed is None:
                        failed = (source, exc)
            if failed is not None:
                self.app.show_toast(
                    self.app.tr(
                        "warn_original_not_deleted",
                        error=failed[1],
                        path=failed[0],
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
        self.media_sources = []
        self._refresh_media_listbox()
        self.transcript_text.delete("1.0", "end")
        self.summary_text.delete("1.0", "end")
        self.transcript_text.focus_set()


class ViewPage(ttk.Frame):
    """查日记页：选择日期，显示当天全部日记。"""

    def __init__(
        self,
        parent: tk.Misc,
        app: MultiDiaryApp,
        initial_date: date | None = None,
    ) -> None:
        super().__init__(parent, padding=(36, 26))
        self.app = app
        self.selected_date = initial_date or date.today()
        self.audio_engine: AudioPlayer | None = None
        self.audio_choices: list[dict] = []
        self._audio_choice_var = tk.StringVar(master=self, value="")
        self._loaded_audio_key: str | None = None
        self._poll_id: str | None = None
        self._updating_scale = False
        self._playback_speed = 1.0
        self._thumb_images = []
        self._media_links: dict[str, tuple[str, Path]] = {}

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
        ttk.Button(
            header,
            text=self.app.tr("btn_search"),
            style="Small.TButton",
            command=self.app.show_search_page,
        ).pack(side="right")

        self.title_label = ttk.Label(
            self, text=self.app.tr("view_title"), style="PageTitle.TLabel"
        )
        self.title_label.pack(anchor="w", pady=(12, 18))

        main = ttk.Frame(self)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=0, minsize=292)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        left = ttk.Frame(main)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 28))
        left.columnconfigure(0, weight=1)

        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        ttk.Label(
            left,
            text=self.app.tr("view_select_hint"),
            style="Field.TLabel",
        ).grid(row=0, column=0, sticky="w")

        calendar_card = tk.Frame(
            left,
            bg=CARD,
            highlightthickness=1,
            highlightbackground=BORDER,
            bd=0,
            padx=4,
            pady=4,
        )
        calendar_card.grid(row=1, column=0, sticky="w", pady=(8, 0))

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

        ttk.Label(
            left,
            text=self.app.tr("view_hint"),
            style="Hint.TLabel",
            justify="left",
            wraplength=290,
        ).grid(row=2, column=0, sticky="w", pady=(12, 0))

        self.date_title = ttk.Label(right, text="", style="Date.TLabel")
        self.date_title.grid(row=0, column=0, sticky="w", pady=(0, 12))

        list_frame = ttk.Frame(right)
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.entries_text = tk.Text(
            list_frame,
            width=50,
            height=7,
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
        self.entries_text.tag_configure(
            "link",
            foreground=ACCENT,
            font=FONT_BODY_BOLD,
            underline=True,
        )
        self.entries_text.bind("<Button-1>", self._on_media_link_click)

        self._build_player(left)

    def _build_player(self, parent: tk.Misc) -> None:
        self.player_frame = ttk.Frame(parent)
        self.player_frame.grid(row=3, column=0, sticky="ew", pady=(16, 0))
        self.player_frame.columnconfigure(0, weight=1)

        ttk.Label(
            self.player_frame,
            text=self.app.tr("player_title"),
            style="Field.TLabel",
        ).grid(row=0, column=0, sticky="w")
        self.audio_choice = ttk.Combobox(
            self.player_frame,
            textvariable=self._audio_choice_var,
            state="readonly",
            width=24,
            font=FONT_BODY,
        )
        self.audio_choice.grid(row=1, column=0, sticky="ew", pady=(6, 10))
        self.audio_choice.bind(
            "<<ComboboxSelected>>", self._on_audio_choice_changed
        )

        controls = ttk.Frame(self.player_frame)
        controls.grid(row=2, column=0, sticky="ew")
        controls.columnconfigure(0, weight=1)

        self.play_button = ttk.Button(
            controls,
            text=self.app.tr("btn_play"),
            style="Play.TButton",
            command=self._toggle_playback,
            width=8,
        )
        self.play_button.grid(row=0, column=0, sticky="w")
        self.speed_button = ttk.Button(
            controls,
            text=self._speed_label(),
            style="Small.TButton",
            command=self._cycle_speed,
            width=5,
        )
        self.speed_button.grid(row=0, column=1, sticky="e")

        self.progress_scale = ttk.Scale(
            controls,
            from_=0,
            to=1,
            orient="horizontal",
            style="Playback.Horizontal.TScale",
            command=self._on_scale_changed,
        )
        self.progress_scale.grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0)
        )
        self.progress_scale.state(["disabled"])

        self.time_label = ttk.Label(
            controls,
            text="00:00 / 00:00",
            style="Hint.TLabel",
        )
        self.time_label.grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )

        self.player_frame.grid_remove()

    def _speed_label(self) -> str:
        if abs(self._playback_speed - round(self._playback_speed)) < 1e-9:
            return f"{self._playback_speed:.1f}×"
        return f"{self._playback_speed:g}×"

    def _format_duration(self, seconds: float) -> str:
        total = max(0, int(seconds or 0))
        hours, remainder = divmod(total, 3600)
        minutes, secs = divmod(remainder, 60)
        if hours:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"

    def _update_time_label(self, current: float, total: float) -> None:
        self.time_label.configure(
            text=f"{self._format_duration(current)} / {self._format_duration(total)}"
        )

    def _set_scale_value(self, value: float) -> None:
        self._updating_scale = True
        try:
            self.progress_scale.set(value)
        finally:
            self._updating_scale = False

    def _configure_progress(self, duration: float) -> None:
        duration = max(0.0, float(duration))
        self.progress_scale.configure(from_=0, to=max(duration, 0.01))
        self.progress_scale.state(["!disabled"])
        self._set_scale_value(0)
        self._update_time_label(0, duration)

    def _disable_progress(self) -> None:
        self.progress_scale.state(["disabled"])
        self.progress_scale.configure(from_=0, to=1)
        self._set_scale_value(0)
        self.time_label.configure(text="00:00 / 00:00")

    def _current_audio_choice(self) -> dict | None:
        label = self._audio_choice_var.get()
        for choice in self.audio_choices:
            if choice["label"] == label:
                return choice
        return None

    def _reset_player(self, clear_choices: bool = True) -> None:
        self._stop_polling()
        if self.audio_engine is not None:
            try:
                self.audio_engine.unload()
            except Exception:
                pass
        self._loaded_audio_key = None
        self.play_button.state(["!disabled"])
        self.play_button.configure(text=self.app.tr("btn_play"))
        self._disable_progress()
        if clear_choices:
            self.audio_choices = []
            self._audio_choice_var.set("")
            self.audio_choice.configure(values=())
            self.player_frame.grid_remove()

    def _update_audio_choices(self, rows: list[dict]) -> None:
        self._reset_player()
        choices = []
        for index, row in enumerate(rows, start=1):
            for media in row.get("media") or []:
                if media.get("kind") != "audio":
                    continue
                relative = (media.get("path") or "").strip()
                if not relative:
                    continue
                path = db.DATA_DIR / relative
                if not path.is_file():
                    continue
                try:
                    key = str(path.resolve())
                except OSError:
                    key = str(path)
                choices.append(
                    {
                        "key": key,
                        "path": path,
                        "label": self.app.tr(
                            "entry_audio_option",
                            index=index,
                            name=media.get("original_name") or path.name,
                        ),
                    }
                )

        self.audio_choices = choices
        if not choices:
            self.audio_choice.configure(values=())
            self._audio_choice_var.set("")
            self.player_frame.grid_remove()
            return

        labels = [choice["label"] for choice in choices]
        self.audio_choice.configure(values=labels)
        self._audio_choice_var.set(labels[0])
        self.player_frame.grid()

    def _on_audio_choice_changed(self, event: tk.Event | None = None) -> None:
        self._reset_player(clear_choices=False)

    def _on_scale_changed(self, value: str) -> None:
        if self._updating_scale or self.audio_engine is None:
            return
        if self._loaded_audio_key is None or not self.audio_engine.has_audio:
            return
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            return
        self.audio_engine.seek(seconds)
        self._update_time_label(seconds, self.audio_engine.duration)
        if self.audio_engine.playing and self._poll_id is None:
            self._poll_id = self.after(80, self._poll_playback)

    def _start_polling(self) -> None:
        self._stop_polling()
        self._poll_id = self.after(80, self._poll_playback)

    def _stop_polling(self) -> None:
        if self._poll_id is not None:
            try:
                self.after_cancel(self._poll_id)
            except tk.TclError:
                pass
            self._poll_id = None

    def _get_engine(self) -> AudioPlayer | None:
        if self.audio_engine is None:
            try:
                self.audio_engine = AudioPlayer()
                self.audio_engine.set_speed(self._playback_speed)
            except Exception as exc:
                self.app.show_toast(
                    self.app.tr("error_audio_playback", error=exc),
                    kind="error",
                )
                return None
        return self.audio_engine

    def _toggle_playback(self) -> None:
        choice = self._current_audio_choice()
        if choice is None:
            return
        engine = self._get_engine()
        if engine is None:
            return

        if self._loaded_audio_key != choice["key"]:
            self._stop_polling()
            self.play_button.state(["disabled"])
            self.play_button.configure(text=self.app.tr("btn_loading"))
            self.update_idletasks()
            try:
                engine.load(choice["path"])
                engine.set_speed(self._playback_speed)
            except Exception as exc:
                self._loaded_audio_key = None
                self.play_button.state(["!disabled"])
                self.play_button.configure(text=self.app.tr("btn_play"))
                self._disable_progress()
                self.app.show_toast(
                    self.app.tr("error_audio_playback", error=exc),
                    kind="error",
                )
                return
            self._loaded_audio_key = choice["key"]
            self._configure_progress(engine.duration)
            self.play_button.state(["!disabled"])

        try:
            if engine.playing:
                engine.pause()
                self._stop_polling()
                self.play_button.configure(text=self.app.tr("btn_play"))
            else:
                engine.play()
                self.play_button.configure(text=self.app.tr("btn_pause"))
                self._start_polling()
        except Exception as exc:
            self.play_button.configure(text=self.app.tr("btn_play"))
            self._stop_polling()
            self.app.show_toast(
                self.app.tr("error_audio_playback", error=exc),
                kind="error",
            )

    def _cycle_speed(self) -> None:
        speeds = (1.0, 1.25, 1.5, 2.0)
        if self._playback_speed in speeds:
            next_index = (speeds.index(self._playback_speed) + 1) % len(speeds)
        else:
            next_index = 0
        self._playback_speed = speeds[next_index]
        self.speed_button.configure(text=self._speed_label())
        if self.audio_engine is None or self._loaded_audio_key is None:
            return
        try:
            self.audio_engine.set_speed(self._playback_speed)
        except Exception as exc:
            self.app.show_toast(
                self.app.tr("error_audio_playback", error=exc),
                kind="error",
            )
            return
        position = self.audio_engine.position
        self._set_scale_value(position)
        self._update_time_label(position, self.audio_engine.duration)

    def _poll_playback(self) -> None:
        self._poll_id = None
        engine = self.audio_engine
        if engine is None or self._loaded_audio_key is None:
            return
        try:
            position = engine.position
            duration = engine.duration
            playing = engine.playing
            finished = engine.finished
        except Exception:
            return
        self._set_scale_value(position)
        self._update_time_label(position, duration)
        if playing:
            self._poll_id = self.after(80, self._poll_playback)
        else:
            self.play_button.configure(text=self.app.tr("btn_play"))
            if finished:
                self._set_scale_value(duration)
                self._update_time_label(duration, duration)

    def destroy(self) -> None:
        self._stop_polling()
        if self.audio_engine is not None:
            try:
                self.audio_engine.close()
            except Exception:
                pass
            self.audio_engine = None
        super().destroy()

    def _on_calendar_selected(self, event: tk.Event) -> None:
        try:
            selected_date = self.calendar.selection_get()
        except ValueError:
            return
        self._show_date(selected_date)

    def _show_date(self, selected_date: date) -> None:
        self.selected_date = selected_date
        date_text = selected_date.isoformat()
        self._reset_player()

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
        self._update_audio_choices(rows)

    def _render_entries(
        self,
        rows: list[dict],
        empty_message: str | None = None,
    ) -> None:
        self.entries_text.configure(state="normal")
        self.entries_text.delete("1.0", "end")
        self._thumb_images = []
        self._media_links = {}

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

                media_items = row.get("media") or []
                if not media_items:
                    self.entries_text.insert(
                        "end", self.app.tr("field_media"), "field"
                    )
                    self.entries_text.insert(
                        "end", self.app.tr("value_no_media"), "muted"
                    )
                for media in media_items:
                    self._render_media(media)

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

    def _render_media(self, media: dict) -> None:
        kind = media.get("kind") or ""
        relative = media.get("path") or ""
        path = db.DATA_DIR / relative
        exists = bool(relative) and path.is_file()
        name = media.get("original_name") or Path(relative).name
        field_key = {
            "audio": "field_audio",
            "image": "field_image",
            "video": "field_video",
        }.get(kind, "field_media")
        self.entries_text.insert("end", self.app.tr(field_key), "field")
        self.entries_text.insert("end", name, "body")
        if not exists:
            self.entries_text.insert(
                "end", "\n" + self.app.tr("media_missing") + "\n", "muted"
            )
            return
        self.entries_text.insert("end", "\n", "body")

        if kind == "audio":
            tag = f"media_link_{media.get('id', id(media))}"
            self._media_links[tag] = ("audio", path)
            self.entries_text.insert(
                "end", self.app.tr("media_play") + "\n", ("link", tag)
            )
            return

        if kind not in ("image", "video"):
            return

        thumbnail = media_service.make_thumbnail(path, kind)
        if thumbnail is not None:
            photo = ImageTk.PhotoImage(thumbnail)
            self._thumb_images.append(photo)
            self.entries_text.image_create("end", image=photo)
            self.entries_text.insert("end", "\n", "body")
        else:
            self.entries_text.insert(
                "end", self.app.tr("media_preview_unavailable") + "\n", "muted"
            )

        tag = f"media_link_{media.get('id', id(media))}"
        self._media_links[tag] = (kind, path)
        caption = (
            self.app.tr("media_view_image")
            if kind == "image"
            else self.app.tr("media_open_video")
        )
        if kind == "video":
            duration = media_service.video_duration(path)
            if duration > 0:
                caption = f"{self._format_duration(duration)} · {caption}"
        self.entries_text.insert("end", caption + "\n", ("link", tag))

    def _on_media_link_click(self, event: tk.Event) -> None:
        index = self.entries_text.index(f"@{event.x},{event.y}")
        for tag in self.entries_text.tag_names(index):
            if tag in self._media_links:
                kind, path = self._media_links[tag]
                self._open_media(kind, path)
                return

    def _open_media(self, kind: str, path: Path) -> None:
        if not path.is_file():
            self.app.show_toast(
                self.app.tr("warn_media_missing", path=path),
                kind="warning",
            )
            return
        if kind == "audio":
            self._play_audio_media(path)
            return
        if kind == "image":
            self._open_image_viewer(path)
            return
        try:
            media_service.open_with_system(path)
        except OSError as exc:
            self.app.show_toast(
                self.app.tr("error_open_media", error=exc),
                kind="error",
            )

    def _play_audio_media(self, path: Path) -> None:
        for choice in self.audio_choices:
            if choice["path"] == path:
                label = choice["label"]
                if self._audio_choice_var.get() != label:
                    self._audio_choice_var.set(label)
                    self._reset_player(clear_choices=False)
                if self.audio_engine is not None and self.audio_engine.playing:
                    return
                self._toggle_playback()
                return

    def _open_image_viewer(self, path: Path) -> None:
        try:
            with Image.open(path) as original:
                image = ImageOps.exif_transpose(original)
                if image.mode not in ("RGB", "RGBA"):
                    image = image.convert("RGBA")
                else:
                    image = image.copy()
            max_width = max(480, self.winfo_screenwidth() - 180)
            max_height = max(360, self.winfo_screenheight() - 180)
            image.thumbnail((min(1100, max_width), min(760, max_height)), Image.Resampling.LANCZOS)
        except Exception as exc:
            self.app.show_toast(
                self.app.tr("error_view_image", error=exc),
                kind="error",
            )
            return

        viewer = tk.Toplevel(self)
        viewer.title(f"{self.app.tr('field_image')}{path.name}")
        viewer.configure(bg=PAPER)
        frame = ttk.Frame(viewer, padding=14)
        frame.pack(fill="both", expand=True)
        photo = ImageTk.PhotoImage(image, master=viewer)
        image_label = tk.Label(frame, image=photo, bg=PAPER, bd=0)
        image_label.image = photo
        image_label.pack(fill="both", expand=True)
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(10, 0))
        ttk.Button(
            buttons,
            text=self.app.tr("image_viewer_open_external"),
            style="Small.TButton",
            command=lambda: self._open_external_image(path),
        ).pack(side="left")
        ttk.Button(
            buttons,
            text=self.app.tr("btn_close"),
            style="Ghost.TButton",
            command=viewer.destroy,
        ).pack(side="right")
        viewer.transient(self.winfo_toplevel())
        viewer.focus_set()

    def _open_external_image(self, path: Path) -> None:
        try:
            media_service.open_with_system(path)
        except OSError as exc:
            self.app.show_toast(
                self.app.tr("error_open_media", error=exc),
                kind="error",
            )


class SearchPage(ttk.Frame):
    """搜索页：在转写文字和总结中查找关键字。"""

    def __init__(self, parent: tk.Misc, app: MultiDiaryApp) -> None:
        super().__init__(parent, padding=(36, 26))
        self.app = app
        self.query_var = tk.StringVar(master=self, value="")
        self._result_links: dict[str, str] = {}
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

        ttk.Label(
            self, text=self.app.tr("search_title"), style="PageTitle.TLabel"
        ).pack(anchor="w", pady=(12, 18))

        search_row = ttk.Frame(self)
        search_row.pack(fill="x")
        ttk.Label(
            search_row,
            text=self.app.tr("search_label"),
            style="Field.TLabel",
        ).pack(side="left")
        self.query_entry = ttk.Entry(
            search_row,
            textvariable=self.query_var,
            font=FONT_TEXT,
            width=40,
        )
        self.query_entry.pack(side="left", fill="x", expand=True, padx=(12, 0))
        self.query_entry.bind("<Return>", lambda event: self._run_search())
        ttk.Button(
            search_row,
            text=self.app.tr("btn_search_action"),
            style="Small.TButton",
            command=self._run_search,
        ).pack(side="left", padx=(10, 0))

        ttk.Label(
            self,
            text=self.app.tr("search_hint"),
            style="Hint.TLabel",
            justify="left",
            wraplength=700,
        ).pack(anchor="w", pady=(10, 12))

        self.status_label = ttk.Label(self, text="", style="Hint.TLabel")
        self.status_label.pack(anchor="w", pady=(0, 10))

        list_frame = ttk.Frame(self)
        list_frame.pack(fill="both", expand=True)
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        self.results_text = tk.Text(
            list_frame,
            width=50,
            height=16,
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
        self.results_text.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.results_text.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.results_text.configure(yscrollcommand=scrollbar.set)

        self.results_text.tag_configure(
            "entry_title",
            font=(FONT_FAMILY, 11, "bold"),
            foreground=INK,
            spacing1=2,
            spacing3=2,
        )
        self.results_text.tag_configure("meta", font=FONT_HINT, foreground=MUTED)
        self.results_text.tag_configure(
            "field", font=FONT_BODY_BOLD, foreground=ACCENT, spacing1=8
        )
        self.results_text.tag_configure("body", font=FONT_BODY, foreground=INK)
        self.results_text.tag_configure("muted", foreground=MUTED)
        self.results_text.tag_configure("separator", foreground=BORDER_STRONG)
        self.results_text.tag_configure(
            "empty",
            font=(FONT_FAMILY, 11),
            foreground=MUTED,
            justify="center",
            spacing1=48,
        )
        self.results_text.tag_configure(
            "link", foreground=ACCENT, font=FONT_BODY_BOLD, underline=True
        )
        self.results_text.bind("<Button-1>", self._on_result_click)
        self.query_entry.focus_set()

    def _run_search(self) -> None:
        keyword = self.query_var.get().strip()
        if not keyword:
            self.app.show_toast(
                self.app.tr("warn_search_empty"),
                kind="warning",
            )
            return
        try:
            results = search.search_entries(keyword)
        except (sqlite3.Error, ValueError) as exc:
            self.app.show_toast(
                self.app.tr("search_failed_message", error=exc),
                kind="error",
            )
            return
        self._render_results(results, keyword)

    def _render_results(self, results: list[dict], keyword: str) -> None:
        self.results_text.configure(state="normal")
        self.results_text.delete("1.0", "end")
        self._result_links = {}
        if not results:
            self.status_label.configure(text="")
            self.results_text.insert(
                "end",
                self.app.tr("search_no_results", keyword=keyword),
                "empty",
            )
        else:
            self.status_label.configure(
                text=self.app.tr(
                    "search_results_count", count=len(results), keyword=keyword
                )
            )
            for index, entry in enumerate(results, start=1):
                if index > 1:
                    self.results_text.insert("end", "\n" + "─" * 56 + "\n\n", "separator")
                created_at = (entry.get("created_at") or "").replace("T", " ")
                date_text = entry.get("date", "")
                time_text = created_at[11:] if len(created_at) >= 19 else created_at
                self.results_text.insert(
                    "end",
                    f"{date_text}   {time_text}\n",
                    "entry_title",
                )
                matches = entry.get("matches") or []
                if not matches:
                    self.results_text.insert(
                        "end",
                        self.app.tr("value_empty"),
                        "muted",
                    )
                for match in matches:
                    self.results_text.insert(
                        "end",
                        self.app.tr(match["label_key"]) + "：",
                        "field",
                    )
                    self.results_text.insert(
                        "end", match["snippet"] + "\n", "body"
                    )
                tag = f"search_result_{index}"
                self._result_links[tag] = entry["date"]
                self.results_text.insert(
                    "end",
                    self.app.tr("search_result_view") + "\n",
                    ("link", tag),
                )
        self.results_text.configure(state="disabled")
        self.results_text.yview_moveto(0.0)

    def _on_result_click(self, event: tk.Event) -> None:
        index = self.results_text.index(f"@{event.x},{event.y}")
        for tag in self.results_text.tag_names(index):
            if tag in self._result_links:
                self.app.show_view_page(self._result_links[tag])
                return


class SettingsPage(ttk.Frame):
    """设置页：文件存储位置、默认媒体处理方式、语言。"""

    def __init__(self, parent: tk.Misc, app: MultiDiaryApp) -> None:
        super().__init__(parent, padding=(36, 26))
        self.app = app
        self.data_dir_var = tk.StringVar(
            master=self, value=self.app.settings["data_dir"]
        )
        self.media_action_var = tk.StringVar(
            master=self,
            value=self.app.settings.get(
                "default_media_action", settings.DEFAULT_MEDIA_ACTION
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

        # 默认文件处理方式
        self.media_label = ttk.Label(
            form,
            text=self.app.tr("settings_media_label"),
            style="Field.TLabel",
        )
        self.media_label.grid(row=3, column=0, sticky="w")

        media_row = ttk.Frame(form)
        media_row.grid(row=4, column=0, sticky="w", pady=(8, 24))
        self.copy_radio = ttk.Radiobutton(
            media_row,
            text=self.app.tr("radio_copy"),
            variable=self.media_action_var,
            value="copy",
            style="Audio.TRadiobutton",
            command=self._on_setting_changed,
        )
        self.copy_radio.pack(side="left")
        self.move_radio = ttk.Radiobutton(
            media_row,
            text=self.app.tr("radio_move"),
            variable=self.media_action_var,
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
        self.media_label.configure(text=self.app.tr("settings_media_label"))
        self.copy_radio.configure(text=self.app.tr("radio_copy"))
        self.move_radio.configure(text=self.app.tr("radio_move"))
        self.language_label.configure(text=self.app.tr("settings_language_label"))
        self.zh_radio.configure(text=self.app.tr("language_zh"))
        self.en_radio.configure(text=self.app.tr("language_en"))
        self.auto_save_hint.configure(text=self.app.tr("settings_auto_save_hint"))

    def _restore_choice_vars(self) -> None:
        """保存失败时，把控件恢复成当前已经生效的设置值。"""
        self.data_dir_var.set(str(db.DATA_DIR))
        self.media_action_var.set(
            self.app.settings.get(
                "default_media_action", settings.DEFAULT_MEDIA_ACTION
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
        new_action = self.media_action_var.get()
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
                "default_media_action": new_action,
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
