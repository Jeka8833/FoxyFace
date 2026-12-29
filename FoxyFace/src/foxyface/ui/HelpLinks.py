_SITE: str = "https://foxyface.jeka8833.pp.ua"
_GITHUB: str = "https://github.com/Jeka8833/FoxyFace"

WEBSITE: str = f"{_SITE}/"
FIRST_SETUP: str = f"{_SITE}/docs/FirstSetup/"
OTHER_CAMERA: str = f"{_SITE}/docs/FoxyFace/connection/Using-another-device-as-a-camera"
UPDATE_BABBLE_MODEL: str = f"{_SITE}/docs/FoxyFace/ui/babble/Update-Babble-Model"
ISSUES: str = f"{_GITHUB}/issues"
RELEASES: str = f"{_GITHUB}/releases"

_DEFAULT_PAGE: str = f"{_SITE}/docs/FoxyFace/"

_WINDOW_PAGES: dict[str, str | None] = {
    "MainWindow": FIRST_SETUP,
    "CameraSettingsWindow": f"{_SITE}/docs/FoxyFace/ui/camera/Camera-Settings",
    "MediaPipeSettingsWindow": f"{_SITE}/docs/FoxyFace/ui/mediapipe/MediaPipe-Settings",
    "MediaPipeTongueSettingsWindow": f"{_SITE}/docs/FoxyFace/ui/tongue/MediaPipe-Tongue-Settings",
    "BabbleSettingsWindow": f"{_SITE}/docs/FoxyFace/ui/babble/Babble-Settings",
    "AutoCalibrationWindow": f"{_SITE}/docs/FoxyFace/ui/calibration/Auto-Calibration",
    "CalibrationWindow": f"{_SITE}/docs/FoxyFace/ui/calibration/FoxyFace-Calibration",
    "RouterWindow": f"{_SITE}/docs/FoxyFace/ui/output/",
    "VrchatConflictWindow": f"{_SITE}/docs/FoxyFace/ui/output/Who-Moves-Your-Avatar",
    "OutputCheckWindow": f"{_SITE}/docs/FoxyFace/ui/output/Check-Avatar",
    "OutputDetailsWindow": f"{_SITE}/docs/Troubleshooting#report-a-problem",
    "AutoRunSettingsWindow": f"{_SITE}/docs/FoxyFace/ui/main/Start-Apps-Automatically",
    "HasUpdateWindow": RELEASES,
    "ImagePreviewWindow": None,
}


def get_window_page(window_name: str) -> str:
    return _WINDOW_PAGES.get(window_name) or _DEFAULT_PAGE
