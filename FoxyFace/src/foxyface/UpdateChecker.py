import logging
from concurrent.futures import Future
from threading import Event, Thread

import requests
from packaging.version import Version

from foxyface.AppConstants import AppConstants
from foxyface.config.ConfigManager import ConfigManager
from foxyface.ui.windows.HasUpdateWindow import HasUpdateWindow
from foxyface.ui.windows.MainWindow import MainWindow

_logger = logging.getLogger(__name__)


class UpdateChecker:
    __VERSION_FILE_URL = "https://raw.githubusercontent.com/Jeka8833/FoxyFace/refs/heads/main/FoxyFace/current_release.json"
    __HEADERS = {"User-Agent": f"FoxyFace-{str(AppConstants.VERSION)}"}
    __TIMEOUT_SECONDS = 10.0

    def __init__(self, config_manager: ConfigManager, main_window: MainWindow):
        self.__config_manager = config_manager
        self.__main_window = main_window

        self.__close_event = Event()

        self.__update_window: HasUpdateWindow | None = None

        self.__main_window.check_updates_signal.connect(self.user_check)

    def startup_check(self) -> None:
        if str(AppConstants.VERSION) != self.__config_manager.config.gui.auto_updater_version_skip:
            self.manual_check()
        else:
            _logger.info("Skipping update check")

    def manual_check(self) -> Future[bool]:
        future = Future[bool]()

        Thread(target=lambda: future.set_result(self.__update_check()), daemon=True, name="Update Checker").start()

        return future

    def user_check(self) -> None:
        Thread(target=self.__answer_user, daemon=True, name="Update Checker").start()

    def close(self) -> None:
        self.__close_event.set()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __answer_user(self) -> None:
        try:
            if not self.__find_update():
                self.__show_answer(f"You have the latest version: {AppConstants.VERSION}")
        except Exception:
            _logger.warning("Failed to check for updates", exc_info=True, stack_info=True)

            self.__show_answer("Could not check for updates. Check your internet connection and try again.")

    def __show_answer(self, text: str) -> None:
        if not self.__close_event.is_set():
            self.__main_window.update_answer_signal.emit(text)

    def __update_check(self) -> bool:
        try:
            self.__find_update()

            return not self.__close_event.is_set()
        except Exception:
            _logger.warning("Failed to check for updates", exc_info=True, stack_info=True)

        return False

    def __find_update(self) -> bool:
        request_result = requests.get(UpdateChecker.__VERSION_FILE_URL, headers=UpdateChecker.__HEADERS,
                                      timeout=UpdateChecker.__TIMEOUT_SECONDS)

        if self.__close_event.is_set():
            return False

        json_content = request_result.json()

        founded_version = Version(json_content['version'])
        force = bool(json_content.get('force', False))

        if not force and AppConstants.VERSION >= founded_version:
            return False

        _logger.info(f"New version of FoxyFace is available: {founded_version}")

        self.__main_window.has_update_signal.emit(founded_version)
        return True
