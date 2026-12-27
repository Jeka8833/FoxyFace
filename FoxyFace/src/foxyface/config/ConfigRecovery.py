import logging
from typing import Any

from foxyface.config.schemas.Config import Config

_logger = logging.getLogger(__name__)


class ConfigRecovery:
    """Takes everything that is correct from a config that can't be loaded as a whole."""

    @staticmethod
    def recover(saved: dict[str, Any]) -> Config:
        values = Config().to_dict()
        ConfigRecovery.__merge(values, values, saved, "")

        return Config.from_dict(values)

    @staticmethod
    def __merge(root: dict[str, Any], target: dict[str, Any], saved: dict[str, Any], path: str):
        """`target` is a part of `root`, and `root` can be loaded before and after the call."""
        for key, value in saved.items():
            has_default = key in target
            default = target.get(key)

            target[key] = value
            if ConfigRecovery.__is_valid(root):
                continue

            if has_default:
                target[key] = default
            else:
                del target[key]

            if isinstance(value, dict) and isinstance(default, dict):
                ConfigRecovery.__merge(root, default, value, f"{path}{key}.")
            else:
                _logger.warning(f"Wrong value in the config, it is ignored: {path}{key}")

    @staticmethod
    def __is_valid(values: dict[str, Any]) -> bool:
        # noinspection PyBroadException
        try:
            Config.from_dict(values)
            return True
        except Exception:
            return False
