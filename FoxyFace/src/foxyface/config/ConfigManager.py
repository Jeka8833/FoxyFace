import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from foxyface.config.ConfigMigrationManager import ConfigMigrationManager
from foxyface.config.ConfigRecovery import ConfigRecovery
from foxyface.config.ConfigUpdateListener import ConfigUpdateListener
from foxyface.config.schemas.Config import Config

_logger = logging.getLogger(__name__)


class ConfigManager:
    def __init__(self, path: Path):
        self.__path: Path = path

        self.__thread_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="Config Manager")
        self.__last_hash: int = 0

        self.__migration_manager: ConfigMigrationManager = ConfigMigrationManager()

        self.config: Config = Config()

        self.__update_listeners: dict[ConfigUpdateListener, None] = {}

    @property
    def directory(self) -> Path:
        return self.__path.parent

    def load(self, wait: bool = False):
        try:
            future = self.__thread_pool.submit(self.__read_task)

            if wait:
                future.result()
        except Exception:
            pass

    def write(self, wait: bool = False):
        try:
            future = self.__thread_pool.submit(self.__write_task)

            if wait:
                future.result()
        except Exception:
            pass

    def hard_reset(self, wait: bool = False):
        try:
            future = self.__thread_pool.submit(self.__hard_reset_task)

            if wait:
                future.result()
        except Exception:
            pass

    def close(self):
        self.__thread_pool.shutdown(wait=True, cancel_futures=True)
        self.__write_task()

    def create_update_listener(self, update_callback: Callable[["ConfigManager"], None],
                               watched_elements: list[Callable[[Config], Any]] | None = None,
                               call_on_create: bool = False) -> ConfigUpdateListener:
        listener = ConfigUpdateListener(self, update_callback, call_on_create, watched_elements)

        self.__update_listeners[listener] = None

        return listener

    def unregister_update_listener(self, listener: ConfigUpdateListener):
        self.__update_listeners.pop(listener, None)

    def check_update_listener(self, listener: ConfigUpdateListener):
        try:
            self.__thread_pool.submit(listener.call_update)
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __read_task(self):
        self.__call_listeners()

        try:
            if self.__path.exists():
                self.__read_file()
        except Exception:
            _logger.warning("Failed to load config", exc_info=True, stack_info=True)

            self.__keep_damaged_file()

        self.__write_task()

    def __read_file(self):
        json_text = self.__path.read_text(encoding="utf-8")

        try:
            config = Config.from_json(json_text)
            json_hash = hash(json_text)
        except Exception:
            values = json.loads(json_text)
            if not isinstance(values, dict):
                raise

            _logger.warning("The config has wrong values, the correct ones will be used", exc_info=True)

            config = ConfigRecovery.recover(values)
            json_hash = 0

            self.__keep_damaged_file()

        self.__migration_manager.try_migrate(config)

        self.config = config

        self.__last_hash = json_hash

    def __keep_damaged_file(self):
        old_path = self.__path.with_suffix(self.__path.suffix + ".old")

        try:
            self.__path.replace(old_path)

            _logger.warning(f"The damaged config was saved as {old_path}")
        except Exception:
            _logger.warning("Failed to save the damaged config", exc_info=True, stack_info=True)

    def __write_task(self):
        try:
            self.__path.parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            _logger.info("Failed to create config directory", exc_info=True, stack_info=True)

        try:
            json_text = self.config.to_json(indent=2)

            if hash(json_text) == self.__last_hash:
                _logger.info("Config did not change")
                return

            try:
                self.__write_file(json_text)

                self.__last_hash = hash(json_text)

                _logger.info("Config saved")
            except OSError:
                _logger.warning("Failed to write config", exc_info=True, stack_info=True)

            _logger.info(f"Config applied, {self.__call_listeners()} listeners called")
        except Exception:
            _logger.warning("Failed to save config", exc_info=True, stack_info=True)

    def __write_file(self, json_text: str):
        temporary_path = self.__path.with_suffix(self.__path.suffix + ".tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            file.write(json_text)
            file.flush()
            os.fsync(file.fileno())

        temporary_path.replace(self.__path)

    def __call_listeners(self) -> int:
        return sum(listener.call_update() for listener in list(self.__update_listeners))

    def __hard_reset_task(self):
        try:
            self.__path.replace(self.__path.with_suffix(self.__path.suffix + ".old"))
        except Exception:
            _logger.warning("Failed to keep the old config", exc_info=True, stack_info=True)

        self.config = Config()
        self.__last_hash = 0
        self.__read_task()
