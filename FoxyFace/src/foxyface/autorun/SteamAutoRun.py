import logging
from pathlib import Path
from threading import Thread

from foxyface.autorun import SystemLauncher
from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.schemas.core.AutoRunConfig import AutoRunAppConfig

_logger = logging.getLogger(__name__)

_STEAM_ERROR: str = "Steam did not open. Check that it is installed"


class SteamAutoRun:
    def __init__(self, config_manager: ConfigManager):
        self.__config_manager = config_manager

        self.__thread: Thread | None = None
        self.__errors: dict[AutoRunAppConfig, str] = {}

    def run(self):
        if self.__thread is not None and self.__thread.is_alive():
            return

        self.__errors = {}
        self.__thread = Thread(target=self.__run_apps, args=(self.__config_manager.config.auto_run.apps,), daemon=True,
                               name="Auto Run Application Thread")
        self.__thread.start()

    def get_error(self, app: AutoRunAppConfig) -> str | None:
        return self.__errors.get(app)

    def __run_apps(self, apps: list[AutoRunAppConfig]):
        for app in apps:
            try:
                if app.steam_id:
                    SystemLauncher.open_url(f"steam://rungameid/{app.steam_id}")
                else:
                    SystemLauncher.open_app(Path(app.path))
                _logger.info(f"Started {app.name}")
            except FileNotFoundError:
                _logger.warning(f"Failed to start {app.name}, it is not found: {app.path}")

                self.__errors[app] = _STEAM_ERROR if app.steam_id else "The file is not found"
            except PermissionError:
                _logger.warning(f"Failed to start {app.name}, no permission: {app.path}")

                self.__errors[app] = "This file may not run as a program. Allow it in the properties of the file"
            except Exception as e:
                _logger.warning(f"Failed to start {app.name}", exc_info=True, stack_info=True)

                self.__errors[app] = _STEAM_ERROR if app.steam_id else str(e)
