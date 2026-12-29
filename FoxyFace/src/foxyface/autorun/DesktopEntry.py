import configparser
import logging
from pathlib import Path

_logger = logging.getLogger(__name__)

SUFFIX: str = ".desktop"
_SECTION: str = "Desktop Entry"


def read_value(path: Path, key: str) -> str | None:
    if path.suffix != SUFFIX:
        return None

    parser = configparser.ConfigParser(interpolation=None, strict=False, delimiters=("=",), comment_prefixes=("#",))
    try:
        parser.read_string(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, configparser.Error) as e:
        _logger.debug(f"Failed to read {path}: {e}")
        return None
    return parser.get(_SECTION, key, fallback=None)
