import os
import shutil
import subprocess
import sys
from pathlib import Path

from foxyface.autorun import DesktopEntry

_ANSWER_TIMEOUT_SECONDS: float = 5.0


def open_url(url: str):
    if sys.platform == "win32":
        os.startfile(url)
    elif sys.platform == "darwin":
        _run_tool("open", url)
    elif shutil.which("xdg-open"):
        _run_tool("xdg-open", url)
    else:
        _run_tool("gio", "open", url)


def open_app(path: Path):
    path = path.resolve(strict=True)

    if sys.platform == "win32":
        os.startfile(path, cwd=path.parent)
    elif sys.platform == "darwin":
        _run_tool("open", str(path))
    elif path.suffix == DesktopEntry.SUFFIX:
        _run_tool("gio", "launch", str(path))
    else:
        subprocess.Popen([path], cwd=path.parent, start_new_session=True, stderr=sys.__stderr__)


def _run_tool(*command: str):
    if shutil.which(command[0]) is None:
        raise RuntimeError(f"The system does not have {command[0]}")

    process = subprocess.Popen(command, start_new_session=True, stderr=sys.__stderr__)
    try:
        code = process.wait(_ANSWER_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return
    if code != 0:
        raise RuntimeError(f"The system could not open it, {command[0]} returned {code}")
