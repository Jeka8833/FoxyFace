import copy
import logging
from typing import Any, Callable, TYPE_CHECKING

from foxyface.config.schemas.Config import Config

if TYPE_CHECKING:
    from foxyface.config.ConfigManager import ConfigManager

_logger = logging.getLogger(__name__)


class ConfigUpdateListener:
    def __init__(self, config_manager: "ConfigManager", update_callback: Callable[["ConfigManager"], None],
                 call_on_create: bool = False, watched_elements: list[Callable[[Config], Any]] | None = None):
        self.__config_manager = config_manager
        self.__update_callback: Callable[[ConfigManager], None] = update_callback
        self.__watched_elements: list[Callable[[Config], Any]] | None = watched_elements

        self.__previous_values: list[Any] | None = copy.deepcopy(self.__get_values())

        if call_on_create:
            try:
                self.__update_callback(self.__config_manager)
            except Exception:
                _logger.warning("Failed to call update", exc_info=True, stack_info=True)

    def __get_values(self) -> list[Any]:
        return [element(self.__config_manager.config) for element in self.__watched_elements or ()]

    def call_update(self) -> bool:
        try:
            if self.__watched_elements is None:
                self.__update_callback(self.__config_manager)
                return True

            values = self.__get_values()
            if values != self.__previous_values:
                values = copy.deepcopy(values)
                self.__previous_values = None
                self.__update_callback(self.__config_manager)
                self.__previous_values = values
                return True
        except Exception:
            _logger.warning("Failed to call update", exc_info=True, stack_info=True)

        return False

    def unregister(self):
        self.__config_manager.unregister_update_listener(self)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.unregister()
