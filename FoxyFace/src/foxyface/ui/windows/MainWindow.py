import logging

from PySide6.QtCore import QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import QApplication, QMessageBox
from packaging.version import Version

from foxyface.AppConstants import AppConstants
from foxyface.LoggerManager import LoggerManager
from foxyface.autorun.SteamAutoRun import SteamAutoRun
from foxyface.config.ConfigManager import ConfigManager
from foxyface.pipline.BabblePipeline import BabblePipeline
from foxyface.pipline.CameraPipeline import CameraPipeline
from foxyface.pipline.MediaPipePipeline import MediaPipePipeline
from foxyface.pipline.MediaPipeTonguePipeline import MediaPipeTonguePipeline
from foxyface.pipline.ProcessingPipeline import ProcessingPipeline
from foxyface.pipline.RouterPipeline import RouterPipeline, RouterTarget, VrchatConflict
from foxyface.pipline.calibration.AutoCalibrationEndpoint import AutoCalibrationEndpoint
from foxyface.ui import HelpLinks, UiImageUtil
from foxyface.ui.FoxyWindow import FoxyWindow
from foxyface.ui.qtcreator.ui_mainwindow import Ui_MainWindow
from foxyface.ui.windows.AutoCalibrationWindow import AutoCalibrationWindow
from foxyface.ui.windows.AutoRunSettingsWindow import AutoRunSettingsWindow
from foxyface.ui.windows.BabbleSettingsWindow import BabbleSettingsWindow
from foxyface.ui.windows.CalibrationWindow import CalibrationWindow
from foxyface.ui.windows.CameraSettingsWindow import CameraSettingsWindow
from foxyface.ui.windows.HasUpdateWindow import HasUpdateWindow
from foxyface.ui.windows.MediaPipeSettingsWindow import MediaPipeSettingsWindow
from foxyface.ui.windows.MediaPipeTongueSettingsWindow import MediaPipeTongueSettingsWindow
from foxyface.ui.windows.RouterWindow import RouterWindow
from foxyface.ui.windows.VrchatConflictWindow import VrchatConflictWindow

_logger = logging.getLogger(__name__)

_CONFLICT_DELAY_SECONDS: int = 3


class MainWindow(FoxyWindow):
    camera_fps_signal = Signal(str)
    mediapipe_fps_signal = Signal(str)
    mediapipe_latency_signal = Signal(str)
    mediapipe_tongue_fps_signal = Signal(str)
    mediapipe_tongue_latency_signal = Signal(str)
    babble_fps_signal = Signal(str)
    babble_latency_signal = Signal(str)
    output_pps_signal = Signal(str)
    output_status_signal = Signal(str)
    has_update_signal = Signal(object)
    check_updates_signal = Signal()
    update_answer_signal = Signal(str)

    def __init__(self, config_manager: ConfigManager, camera_pipeline: CameraPipeline,
                 mediapipe_pipeline: MediaPipePipeline, mediapipe_tongue_pipeline: MediaPipeTonguePipeline,
                 babble_pipeline: BabblePipeline, processing_pipeline: ProcessingPipeline,
                 router_pipeline: RouterPipeline,
                 auto_calibration_endpoint: AutoCalibrationEndpoint, steam_auto_run: SteamAutoRun):
        super().__init__()

        self.__config_manager = config_manager
        self.__camera_pipeline = camera_pipeline
        self.__media_pipe_pipeline = mediapipe_pipeline
        self.__media_pipe_tongue_pipeline = mediapipe_tongue_pipeline
        self.__babble_pipeline = babble_pipeline
        self.__processing_pipeline = processing_pipeline
        self.__router_pipeline = router_pipeline
        self.__auto_calibration_endpoint = auto_calibration_endpoint
        self.__steam_auto_run = steam_auto_run

        self.__ui = Ui_MainWindow()
        self.__ui.setupUi(self)
        self.help_button.hide()

        self.__register_events()
        self.__register_signals()

        self.__timer: QTimer = QTimer(self, interval=1000, timerType=Qt.TimerType.VeryCoarseTimer)
        self.__timer.timeout.connect(self.__update_thread)
        self.__timer.timeout.connect(self.__ask_vrchat_conflict)
        self.__timer.start()

        self.setWindowTitle("FoxyFace v" + str(AppConstants.VERSION) + " #StandWithUkraine")

        self.__camera_settings_window: CameraSettingsWindow | None = None
        self.__media_pipe_settings_window: MediaPipeSettingsWindow | None = None
        self.__media_pipe_tongue_settings_window: MediaPipeTongueSettingsWindow | None = None
        self.__babble_settings_window: BabbleSettingsWindow | None = None
        self.__auto_run_settings_window: AutoRunSettingsWindow | None = None
        self.__router_window: RouterWindow | None = None
        self.__auto_calibration_window: AutoCalibrationWindow | None = None
        self.__calibration_window: CalibrationWindow | None = None
        self.__has_update_window: HasUpdateWindow | None = None
        self.__vrchat_conflict_window: VrchatConflictWindow | None = None
        self.__asked_targets: set[RouterTarget] = set()
        self.__conflict_seconds = 0

        self.show()

    def closeEvent(self, event):
        super().closeEvent(event)

        self.__timer.stop()

        QApplication.closeAllWindows()

        event.accept()

    def __update_thread(self):
        try:
            self.camera_fps_signal.emit(f"FPS: {self.__camera_pipeline.get_fps():.1f}")
            self.mediapipe_fps_signal.emit(f"FPS: {self.__processing_pipeline.media_pipe_fps:.1f}")
            self.babble_fps_signal.emit(f"FPS: {self.__processing_pipeline.babble_fps:.1f}")
            self.mediapipe_tongue_fps_signal.emit(f"FPS: {self.__processing_pipeline.media_pipe_tongue_fps:.1f}")

            self.mediapipe_latency_signal.emit(
                f"Latency: {self.__processing_pipeline.media_pipe_latency * 1000.0:.0f} ms")
            self.babble_latency_signal.emit(f"Latency: {self.__processing_pipeline.babble_latency * 1000.0:.0f} ms")
            self.mediapipe_tongue_latency_signal.emit(
                f"Latency: {self.__processing_pipeline.media_pipe_tongue_latency * 1000.0:.0f} ms")

            self.output_pps_signal.emit(f"PPS: {self.__router_pipeline.get_pps():.1f}")
            self.output_status_signal.emit(f"Status: {self.__router_pipeline.get_summary()}")

            model = self.__babble_pipeline.get_model_loader().model
            if model is None or model.is_default_model:
                warning_icon = UiImageUtil.get_warning_icon()
                if warning_icon is not None:
                    self.__ui.open_babble_setting_btn.setIcon(warning_icon)
            else:
                self.__ui.open_babble_setting_btn.setIcon(QIcon())
        except Exception:
            _logger.warning("Failed to update thread", exc_info=True, stack_info=True)

    def __ask_vrchat_conflict(self):
        try:
            conflicts = [conflict for conflict in self.__router_pipeline.get_vrchat_conflicts()
                         if conflict.choice is None]
            targets = {conflict.target for conflict in conflicts}
            self.__asked_targets &= targets

            is_new = not targets <= self.__asked_targets
            self.__conflict_seconds = self.__conflict_seconds + 1 if is_new else 0
            if self.__conflict_seconds < _CONFLICT_DELAY_SECONDS or self.__is_vrchat_conflict_open():
                return

            self.__conflict_seconds = 0
            self.__asked_targets |= targets
            self.__open_vrchat_conflict(conflicts)
        except Exception:
            _logger.warning("Failed to ask about VRChat", exc_info=True, stack_info=True)

    def __choose_vrchat_conflict(self):
        try:
            conflicts = self.__router_pipeline.get_vrchat_conflicts()
            if not self.__is_vrchat_conflict_open() and conflicts:
                self.__open_vrchat_conflict(conflicts)
            if self.__is_vrchat_conflict_open():
                self.__vrchat_conflict_window.raise_()
                self.__vrchat_conflict_window.activateWindow()
        except Exception:
            _logger.warning("Failed to open the question about VRChat", exc_info=True, stack_info=True)

    def __open_vrchat_conflict(self, conflicts: list[VrchatConflict]):
        self.__vrchat_conflict_window = VrchatConflictWindow(self.__router_pipeline, conflicts)

    def __is_vrchat_conflict_open(self) -> bool:
        return self.__vrchat_conflict_window is not None and not self.__vrchat_conflict_window.is_closed.is_set()

    def __register_signals(self):
        self.camera_fps_signal.connect(self.__ui.camera_fps_lbl.setText)
        self.mediapipe_fps_signal.connect(self.__ui.mediapipe_fps_lbl.setText)
        self.mediapipe_latency_signal.connect(self.__ui.mediapipe_latency_lbl.setText)
        self.mediapipe_tongue_fps_signal.connect(self.__ui.mediapipe_tongue_fps_lbl.setText)
        self.mediapipe_tongue_latency_signal.connect(self.__ui.mediapipe_tongue_latency_lbl.setText)
        self.babble_fps_signal.connect(self.__ui.babble_fps_lbl.setText)
        self.babble_latency_signal.connect(self.__ui.babble_latency_lbl.setText)
        self.output_pps_signal.connect(self.__ui.output_pps_lbl.setText)
        self.output_status_signal.connect(self.__ui.output_status_lbl.setText)
        self.has_update_signal.connect(self.__has_update)
        self.update_answer_signal.connect(self.__show_update_answer)

    def __register_events(self):
        self.__ui.open_camera_preview_btn.clicked.connect(self.__open_camera_preview)
        self.__ui.open_camera_settings_btn.clicked.connect(self.__open_camera_setting)

        self.__ui.open_mediapipe_preview_btn.clicked.connect(self.__open_mediapipe_preview)
        self.__ui.open_mediapipe_settings_btn.clicked.connect(self.__open_mediapipe_setting)

        self.__ui.open_mediapipe_tongue_preview_btn.clicked.connect(self.__open_mediapipe_tongue_preview)
        self.__ui.open_mediapipe_tongue_settings_btn.clicked.connect(self.__open_mediapipe_tongue_setting)

        self.__ui.open_babble_preview_btn.clicked.connect(self.__open_babble_preview)
        self.__ui.open_babble_setting_btn.clicked.connect(self.__open_babble_setting_btn)

        self.__ui.open_processing_calibration_btn.clicked.connect(self.__open_processing_calibration)
        self.__ui.open_processing_settings_btn.clicked.connect(self.__open_processing_settings)

        self.__ui.open_output_settings_btn.clicked.connect(self.__open_output_settings)

        self.__ui.start_apps_action.triggered.connect(self.__open_auto_run_settings)
        self.__ui.open_settings_folder_action.triggered.connect(self.__open_settings_folder)
        self.__ui.reset_settings_action.triggered.connect(self.__reset_settings)

        self.__ui.window_help_action.triggered.connect(self.open_help)
        self.__ui.open_log_file_action.triggered.connect(self.__open_log_file)
        self.__ui.check_updates_action.triggered.connect(self.check_updates_signal)
        for action, link in ((self.__ui.first_setup_action, HelpLinks.FIRST_SETUP),
                             (self.__ui.other_camera_action, HelpLinks.OTHER_CAMERA),
                             (self.__ui.update_babble_model_action, HelpLinks.UPDATE_BABBLE_MODEL),
                             (self.__ui.report_problem_action, HelpLinks.ISSUES),
                             (self.__ui.whats_new_action, HelpLinks.RELEASES),
                             (self.__ui.website_action, HelpLinks.WEBSITE)):
            action.triggered.connect(lambda _=False, url=link: QDesktopServices.openUrl(QUrl(url)))

    def __open_camera_preview(self):
        try:
            self.__camera_pipeline.trigger_view_preview()
        except Exception:
            _logger.warning("Failed to open camera preview", exc_info=True, stack_info=True)

    def __open_camera_setting(self):
        try:
            if self.__camera_settings_window is None or self.__camera_settings_window.is_closed.is_set():
                self.__camera_settings_window = CameraSettingsWindow(
                    self.__config_manager,
                    self.__camera_pipeline
                )
            else:
                self.__camera_settings_window.close_event.emit()
        except Exception:
            _logger.warning("Failed to open camera settings", exc_info=True, stack_info=True)

    def __open_mediapipe_preview(self):
        try:
            self.__media_pipe_pipeline.trigger_view_preview()
        except Exception:
            _logger.warning("Failed to open mediapipe preview", exc_info=True, stack_info=True)

    def __open_mediapipe_setting(self):
        try:
            if self.__media_pipe_settings_window is None or self.__media_pipe_settings_window.is_closed.is_set():
                self.__media_pipe_settings_window = MediaPipeSettingsWindow(self.__config_manager)
            else:
                self.__media_pipe_settings_window.close_event.emit()
        except Exception:
            _logger.warning("Failed to open mediapipe settings", exc_info=True, stack_info=True)

    def __open_mediapipe_tongue_preview(self):
        try:
            self.__media_pipe_tongue_pipeline.trigger_view_preview()
        except Exception:
            _logger.warning("Failed to open mediapipe preview", exc_info=True, stack_info=True)

    def __open_mediapipe_tongue_setting(self):
        try:
            if self.__media_pipe_tongue_settings_window is None or self.__media_pipe_tongue_settings_window.is_closed.is_set():
                self.__media_pipe_tongue_settings_window = MediaPipeTongueSettingsWindow(
                    self.__config_manager,
                    self.__media_pipe_tongue_pipeline
                )
            else:
                self.__media_pipe_tongue_settings_window.close_event.emit()
        except Exception:
            _logger.warning("Failed to open mediapipe settings", exc_info=True, stack_info=True)

    def __open_babble_preview(self):
        try:
            self.__babble_pipeline.trigger_view_preview()
        except Exception:
            _logger.warning("Failed to open babble preview", exc_info=True, stack_info=True)

    def __open_babble_setting_btn(self):
        try:
            if self.__babble_settings_window is None or self.__babble_settings_window.is_closed.is_set():
                self.__babble_settings_window = BabbleSettingsWindow(
                    self.__config_manager,
                    self.__babble_pipeline.get_model_loader()
                )
            else:
                self.__babble_settings_window.close_event.emit()
        except Exception:
            _logger.warning("Failed to open babble settings", exc_info=True, stack_info=True)

    def __open_processing_calibration(self):
        try:
            if self.__auto_calibration_window is None or self.__auto_calibration_window.is_closed.is_set():
                self.__auto_calibration_window = AutoCalibrationWindow(
                    self.__config_manager,
                    self.__auto_calibration_endpoint
                )
            else:
                self.__auto_calibration_window.close_event.emit()
        except Exception:
            _logger.warning("Failed to open processing calibration", exc_info=True, stack_info=True)

    def __open_processing_settings(self):
        try:
            if self.__calibration_window is None or self.__calibration_window.is_closed.is_set():
                self.__calibration_window = CalibrationWindow(
                    self.__config_manager,
                    self.__processing_pipeline
                )
            else:
                self.__calibration_window.close_event.emit()
        except Exception:
            _logger.warning("Failed to open processing settings", exc_info=True, stack_info=True)

    def __open_auto_run_settings(self):
        try:
            if self.__auto_run_settings_window is None or self.__auto_run_settings_window.is_closed.is_set():
                self.__auto_run_settings_window = AutoRunSettingsWindow(
                    self.__config_manager,
                    self.__steam_auto_run
                )
            else:
                self.__auto_run_settings_window.close_event.emit()
        except Exception:
            _logger.warning("Failed to open auto run settings", exc_info=True, stack_info=True)

    def __open_settings_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.__config_manager.directory.resolve())))

    @staticmethod
    def __open_log_file():
        path = LoggerManager.LOG_FILE.resolve()
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))

    def __reset_settings(self):
        try:
            answer = QMessageBox.question(
                self, "Reset All Settings",
                "Do you want to reset the camera, the calibration, the output and all other settings?\n\n"
                "The parameters that you turned off for avatars stay. The old settings are kept in the settings folder "
                "in the file config.json.old.",
                QMessageBox.StandardButton.Reset | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel)
            if answer != QMessageBox.StandardButton.Reset:
                return

            for window in QApplication.topLevelWidgets():
                if isinstance(window, FoxyWindow) and window is not self:
                    window.close()
            self.__config_manager.hard_reset()
        except Exception:
            _logger.warning("Failed to reset the settings", exc_info=True, stack_info=True)

    def __show_update_answer(self, text: str):
        QMessageBox.information(self, "Check for Updates", text)

    def __open_output_settings(self):
        try:
            if self.__router_window is None or self.__router_window.is_closed.is_set():
                self.__router_window = RouterWindow(
                    self.__config_manager,
                    self.__router_pipeline
                )
                self.__router_window.choose_clicked.connect(self.__choose_vrchat_conflict)
            else:
                self.__router_window.close_event.emit()
        except Exception:
            _logger.warning("Failed to open output settings", exc_info=True, stack_info=True)

    def __has_update(self, founded_version: Version):
        try:
            if self.__has_update_window is None or self.__has_update_window.is_closed.is_set():
                self.__has_update_window = HasUpdateWindow(
                    self.__config_manager,
                    founded_version
                )
        except Exception:
            _logger.warning("Failed to open has update window", exc_info=True, stack_info=True)
