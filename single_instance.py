"""单实例支持：Windows 命名互斥量 + 激活已有窗口。"""

import ctypes
import os
import time
from ctypes import wintypes

from i18n import TRANSLATIONS

ERROR_ALREADY_EXISTS = 183
SW_SHOW = 5
SW_RESTORE = 9
MUTEX_NAME = "Local\\VoiceDiary_SingleInstance"

_mutex_handle = None

if os.name == "nt":
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _user32 = ctypes.WinDLL("user32", use_last_error=True)

    _kernel32.CreateMutexW.argtypes = [
        ctypes.c_void_p,
        wintypes.BOOL,
        wintypes.LPCWSTR,
    ]
    _kernel32.CreateMutexW.restype = wintypes.HANDLE
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype = wintypes.BOOL
    _kernel32.GetCurrentThreadId.restype = wintypes.DWORD

    _WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    _user32.EnumWindows.argtypes = [_WNDENUMPROC, wintypes.LPARAM]
    _user32.EnumWindows.restype = wintypes.BOOL
    _user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.GetClassNameW.restype = ctypes.c_int
    _user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.GetWindowTextW.restype = ctypes.c_int
    _user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    _user32.GetWindowRect.restype = wintypes.BOOL
    _user32.IsIconic.argtypes = [wintypes.HWND]
    _user32.IsIconic.restype = wintypes.BOOL
    _user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.ShowWindow.restype = wintypes.BOOL
    _user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    _user32.SetForegroundWindow.restype = wintypes.BOOL
    _user32.BringWindowToTop.argtypes = [wintypes.HWND]
    _user32.BringWindowToTop.restype = wintypes.BOOL
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(wintypes.DWORD),
    ]
    _user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    _user32.AttachThreadInput.argtypes = [
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.BOOL,
    ]
    _user32.AttachThreadInput.restype = wintypes.BOOL


def _app_titles() -> set[str]:
    """所有语言下的主窗口标题，例如“语音日记本”“Voice Diary”。"""
    titles = set()
    for table in TRANSLATIONS.values():
        title = table.get("app_title")
        if title:
            titles.add(title)
    return titles


def _find_main_window() -> int | None:
    """查找已经运行的主窗口，跳过提示框等小窗口。"""
    if os.name != "nt":
        return None

    titles = _app_titles()
    found: list[int] = []

    def callback(hwnd, lparam):
        class_name = ctypes.create_unicode_buffer(64)
        _user32.GetClassNameW(hwnd, class_name, 64)
        if class_name.value != "TkTopLevel":
            return True

        title = ctypes.create_unicode_buffer(128)
        _user32.GetWindowTextW(hwnd, title, 128)
        if title.value not in titles:
            return True

        # 最小化时窗口尺寸可能不准确，但标题和类名仍然可以识别。
        if not _user32.IsIconic(hwnd):
            rect = wintypes.RECT()
            if not _user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return True
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            if width < 400 or height < 300:
                return True

        found.append(int(hwnd))
        return False

    callback_ref = _WNDENUMPROC(callback)
    _user32.EnumWindows(callback_ref, 0)
    return found[0] if found else None


def acquire_single_instance() -> bool:
    """获取单实例互斥量。已有实例运行时返回 False。"""
    global _mutex_handle
    if os.name != "nt":
        return True

    handle = _kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if not handle:
        # 无法创建互斥量时不阻塞应用启动。
        return True

    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        _kernel32.CloseHandle(handle)
        return False

    _mutex_handle = handle
    return True


def _force_foreground(hwnd: int) -> None:
    """恢复并激活指定窗口。"""
    if _user32.IsIconic(hwnd):
        _user32.ShowWindow(hwnd, SW_RESTORE)
    else:
        _user32.ShowWindow(hwnd, SW_SHOW)

    foreground = _user32.GetForegroundWindow()
    pid = wintypes.DWORD()
    fg_thread = (
        _user32.GetWindowThreadProcessId(foreground, ctypes.byref(pid))
        if foreground
        else 0
    )
    target_thread = _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    current_thread = _kernel32.GetCurrentThreadId()

    attached: list[int] = []
    if fg_thread and fg_thread != current_thread:
        if _user32.AttachThreadInput(current_thread, fg_thread, True):
            attached.append(fg_thread)
    if (
        target_thread
        and target_thread != current_thread
        and target_thread not in attached
    ):
        if _user32.AttachThreadInput(current_thread, target_thread, True):
            attached.append(target_thread)

    try:
        _user32.BringWindowToTop(hwnd)
        _user32.SetForegroundWindow(hwnd)
    finally:
        for thread in attached:
            _user32.AttachThreadInput(current_thread, thread, False)


def activate_existing_window(wait_seconds: float = 2.0) -> bool:
    """找到已经运行的主窗口，恢复并带到最前面。"""
    if os.name != "nt":
        return False

    deadline = time.monotonic() + wait_seconds
    hwnd = None
    while True:
        hwnd = _find_main_window()
        if hwnd:
            break
        if time.monotonic() >= deadline:
            break
        time.sleep(0.1)

    if not hwnd:
        return False

    _force_foreground(hwnd)
    return True
