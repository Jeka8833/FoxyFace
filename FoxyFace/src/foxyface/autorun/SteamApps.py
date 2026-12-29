import logging
import re
import sys
from pathlib import Path

_logger = logging.getLogger(__name__)

_WINDOWS_AND_LINUX: dict[str, int] = {
    "VRChat": 438100,
    "VRCFaceTracking": 3329480,
    "ChilloutVR": 661130,
    "Resonite": 2519830,
    "Warudo": 2079120,
}
PRESETS: dict[str, int] = {} if sys.platform == "darwin" else _WINDOWS_AND_LINUX

_STEAM_DIRECTORIES: tuple[str, ...] = (
    ".steam/steam",
    ".local/share/Steam",
    ".var/app/com.valvesoftware.Steam/.local/share/Steam",
    "snap/steam/common/.local/share/Steam",
    "Library/Application Support/Steam",
)
_STEAM_KEY: str = r"Software\Valve\Steam"
_UNINSTALL_KEY: str = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"


def is_installed(steam_id: int) -> bool | None:
    directory = _get_steam_directory()
    if directory is None:
        return None

    try:
        text = (directory / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf-8")
    except (OSError, ValueError) as e:
        _logger.debug(f"Failed to read the list of Steam apps: {e}")
        return None
    return re.search(rf'^\s*"{steam_id}"\s+"\d+"\s*$', text, re.MULTILINE) is not None


def get_icon_path(steam_id: int) -> Path | None:
    return _get_windows_icon_path(steam_id) or _get_cached_icon_path(steam_id)


def _get_cached_icon_path(steam_id: int) -> Path | None:
    directory = _get_steam_directory()
    if directory is None:
        return None

    cache = directory / "appcache" / "librarycache"
    icons = [path for path in sorted(cache.glob(f"{steam_id}/*.jpg")) if re.fullmatch("[0-9a-f]{40}", path.stem)]
    icons += cache.glob(f"{steam_id}_icon.jpg")
    return icons[0] if icons else None


def _get_windows_icon_path(steam_id: int) -> Path | None:
    if sys.platform != "win32":
        return None

    import winreg
    icon = _read_value(winreg.HKEY_LOCAL_MACHINE, rf"{_UNINSTALL_KEY}\Steam App {steam_id}", "DisplayIcon")
    return Path(icon) if icon and Path(icon).is_file() else None


def _get_steam_directory() -> Path | None:
    if sys.platform == "win32":
        import winreg
        path = _read_value(winreg.HKEY_CURRENT_USER, _STEAM_KEY, "SteamPath")
        directories = [Path(path)] if path else []
    else:
        directories = [Path.home() / directory for directory in _STEAM_DIRECTORIES]
    return next((directory for directory in directories if (directory / "steamapps").is_dir()), None)


def _read_value(root: int, key: str, name: str) -> str | None:
    import winreg
    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(root, key, access=winreg.KEY_READ | view) as opened:
                return winreg.QueryValueEx(opened, name)[0]
        except OSError as e:
            _logger.debug(f"Failed to read {key} from the registry: {e}")
    return None
