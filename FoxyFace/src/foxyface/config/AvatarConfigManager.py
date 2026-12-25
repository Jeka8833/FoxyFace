import json
import logging
from pathlib import Path
from threading import Lock
from urllib.parse import quote

from foxyface.AppConstants import AppConstants
from foxyface.config.schemas.AvatarConfig import AvatarConfig

_logger = logging.getLogger(__name__)


class AvatarConfigManager:
    """Settings of avatars, one file for each. An avatar without own settings has no file."""

    def __init__(self, directory: Path):
        self.__directory = directory

        self.__lock = Lock()
        self.__configs: dict[str, AvatarConfig] = {}

    def load(self, avatar_id: str) -> AvatarConfig:
        """Reads the file again: the user could replace it."""
        with self.__lock:
            self.__configs[avatar_id] = self.__read(avatar_id)
            return self.__configs[avatar_id]

    def get(self, avatar_id: str) -> AvatarConfig:
        """Do not change the result, give a new config to `save`."""
        with self.__lock:
            if avatar_id not in self.__configs:
                self.__configs[avatar_id] = self.__read(avatar_id)
            return self.__configs[avatar_id]

    def save(self, avatar_id: str, config: AvatarConfig):
        with self.__lock:
            config.file_version = str(AppConstants.VERSION)
            self.__configs[avatar_id] = config

            path = self.__get_path(avatar_id)
            try:
                self.__directory.mkdir(parents=True, exist_ok=True)
                if path.exists() and not self.__is_readable(path):
                    path.replace(path.with_suffix(".json.old"))  # Damaged or from another program, do not lose it

                # A crash in the middle must not damage the old file
                temporary = path.with_suffix(".json.tmp")
                temporary.write_text(config.to_json(indent=2), encoding="utf-8")
                temporary.replace(path)
            except Exception:
                _logger.warning(f"Failed to write the config of the avatar {avatar_id}", exc_info=True,
                                stack_info=True)

    def __read(self, avatar_id: str) -> AvatarConfig:
        path = self.__get_path(avatar_id)
        try:
            if path.exists() and self.__is_readable(path):
                return AvatarConfig.from_json(path.read_text(encoding="utf-8"))
        except Exception:
            _logger.warning(f"Failed to load the config of the avatar {avatar_id}", exc_info=True, stack_info=True)
        return AvatarConfig()

    def __get_path(self, avatar_id: str) -> Path:
        # The id comes from the game, it must not lead to another directory
        return self.__directory / f"{quote(avatar_id, safe='')}.json"

    @staticmethod
    def __is_readable(path: Path) -> bool:
        try:
            values = json.loads(path.read_text(encoding="utf-8"))
            return isinstance(values, dict) and "disabled_outputs" in values
        except ValueError:
            return False
