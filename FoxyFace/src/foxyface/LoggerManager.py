import atexit
import faulthandler
import logging
import os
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


class NativeStderrCapture:
    __STDERR_FD: Final[int] = 2
    __LEVELS: Final[dict[str, int]] = {
        "VERBOSE": logging.DEBUG,
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "FATAL": logging.CRITICAL
    }

    def __init__(self):
        self.__logger = logging.getLogger("native")
        self.__console_fd = os.dup(self.__STDERR_FD)

        read_fd, write_fd = os.pipe()
        os.dup2(write_fd, self.__STDERR_FD)
        os.close(write_fd)

        sys.__stderr__ = open(self.__console_fd, "w", encoding=sys.__stdout__.encoding if sys.__stdout__ else "utf-8",
                              errors="backslashreplace", buffering=1, closefd=False)

        self.__thread = threading.Thread(target=self.__read_loop, args=(read_fd,), daemon=True,
                                         name="Native Stderr Thread")
        self.__thread.start()

    def close(self):
        os.dup2(self.__console_fd, self.__STDERR_FD)
        self.__thread.join(1.0)

    def __read_loop(self, read_fd: int):
        with open(read_fd, "rb") as pipe:
            for line in pipe:
                message = line.decode("utf-8", errors="backslashreplace").strip()
                if not message:
                    continue

                prefix, separator, text = message.partition(": ")
                level = self.__LEVELS.get(prefix) if separator else None
                if level is None:
                    self.__logger.info(message)
                else:
                    self.__logger.log(level, text)


class LoggerManager:
    LOG_FILE: Final[Path] = Path("latest.log")

    @staticmethod
    def init(root_level: int = logging.INFO):
        root_logger = logging.getLogger()
        root_logger.setLevel(root_level)

        file_handler = logging.FileHandler(LoggerManager.LOG_FILE, mode="w", encoding="utf-8")
        file_handler.setFormatter(logging.Formatter(
            u"%(asctime)s [%(levelname)s] %(name)s - (%(filename)s).%(funcName)s(%(lineno)d) [%(threadName)s]: %(message)s"))
        file_handler.setLevel(logging.INFO)
        root_logger.addHandler(file_handler)

        faulthandler.enable(file=file_handler.stream)

        if hasattr(sys.__stdout__, "reconfigure"):
            sys.__stdout__.reconfigure(errors="backslashreplace")

        console_handler = logging.StreamHandler(sys.__stdout__)
        console_handler.setFormatter(logging.Formatter(u"[%(levelname)s]: %(message)s"))
        console_handler.setLevel(logging.NOTSET)
        root_logger.addHandler(console_handler)

        log = logging.getLogger('std')
        sys.stdout = LoggerWriter(log.info)
        sys.stderr = LoggerWriter(log.error)

        try:
            atexit.register(NativeStderrCapture().close)
        except OSError:
            log.warning("Failed to capture native stderr", exc_info=True)
