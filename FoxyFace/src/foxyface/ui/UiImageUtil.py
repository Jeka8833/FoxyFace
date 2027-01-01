import ctypes
import logging
import sys
from ctypes import wintypes
from functools import cache
from importlib import resources

from PySide6.QtCore import QByteArray
from PySide6.QtGui import QPixmap

from foxyface.AppConstants import AppConstants

__logger = logging.getLogger(__name__)

_WM_GETICON: int = 0x007F
_ICON_SMALL: int = 0
_ICON_BIG: int = 1
_GCLP_HICON: int = -14
_GCLP_HICONSM: int = -34


def allow_change_windows_icon():
    try:
        myappid = u'com.Jeka8833.FoxyFace'

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        __logger.info("Failed to set app id, app is not Windows")


def set_window_class_icon(window_id: int) -> None:
    if sys.platform != "win32":
        return

    try:
        user32 = __get_user32()
        for index, icon_type in ((_GCLP_HICON, _ICON_BIG), (_GCLP_HICONSM, _ICON_SMALL)):
            icon = __get_class_icon(window_id, icon_type)
            if icon:
                user32.SetClassLongPtrW(window_id, index, icon)
    except Exception:
        __logger.warning("Failed to set the window class icon", exc_info=True, stack_info=True)


__class_icons: dict[int, int] = {}


def __get_class_icon(window_id: int, icon_type: int) -> int | None:
    if icon_type not in __class_icons:
        user32 = __get_user32()
        icon = user32.CopyIcon(user32.SendMessageW(window_id, _WM_GETICON, icon_type, 0))
        if not icon:
            return None
        __class_icons[icon_type] = icon

    return __class_icons[icon_type]


@cache
def __get_user32():
    user32 = ctypes.WinDLL("user32")
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.SendMessageW.restype = ctypes.c_void_p
    user32.CopyIcon.argtypes = [ctypes.c_void_p]
    user32.CopyIcon.restype = ctypes.c_void_p
    user32.SetClassLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
    user32.SetClassLongPtrW.restype = ctypes.c_void_p
    return user32


@cache
def get_window_icon() -> QPixmap | None:
    return __load_image("icon.png")


@cache
def get_no_image_icon() -> QPixmap | None:
    return __load_image("no-image.jpg")


@cache
def get_warning_icon() -> QPixmap | None:
    return __load_image("warning.png")


def __load_image(path: str) -> QPixmap | None:
    try:
        with resources.as_file(AppConstants.get_file_from_assets(path)) as path:
            return QPixmap(path)
    except Exception:
        __logger.warning(f"Failed to load image {path}", exc_info=True, stack_info=True)

        return None
