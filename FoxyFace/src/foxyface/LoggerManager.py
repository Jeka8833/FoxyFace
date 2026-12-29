import faulthandler
import logging
import sys
import threading
from pathlib import Path
from typing import Final


class LoggerWriter:
    __thread_state = threading.local()

    def __init__(self, level):
        self.level = level

    def write(self, message):
        msg = message.strip()
        if not msg:
            return

        if getattr(LoggerWriter.__thread_state, "is_writing", False):
            LoggerWriter.__write_to_console(msg)
            return

        LoggerWriter.__thread_state.is_writing = True
        try:
            self.level(msg)
        finally:
            LoggerWriter.__thread_state.is_writing = False

    @staticmethod
    def __write_to_console(msg: str):
        try:
            sys.__stderr__.write(f"{msg}\n")
        except Exception:
            pass

    def flush(self):
        pass


class LoggerManager:
    LOG_FILE: Final[Path] = Path("latest.log")

    @staticmethod
    def init(root_level: int = logging.INFO):
        faulthandler.enable()

        root_logger = logging.getLogger()
        root_logger.setLevel(root_level)

        file_handler = logging.FileHandler(LoggerManager.LOG_FILE, mode="w", encoding="utf-8")
        file_handler.setFormatter(logging.Formatter(
            u"%(asctime)s [%(levelname)s] %(name)s - (%(filename)s).%(funcName)s(%(lineno)d) [%(threadName)s]: %(message)s"))
        file_handler.setLevel(logging.INFO)
        root_logger.addHandler(file_handler)

        if hasattr(sys.__stdout__, "reconfigure"):
            sys.__stdout__.reconfigure(errors="backslashreplace")

        console_handler = logging.StreamHandler(sys.__stdout__)
        console_handler.setFormatter(logging.Formatter(u"[%(levelname)s]: %(message)s"))
        console_handler.setLevel(logging.NOTSET)
        root_logger.addHandler(console_handler)

        log = logging.getLogger('std')
        sys.stdout = LoggerWriter(log.info)
        sys.stderr = LoggerWriter(log.error)
