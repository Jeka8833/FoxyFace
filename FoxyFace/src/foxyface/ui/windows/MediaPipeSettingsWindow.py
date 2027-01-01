import logging
import platform

from PySide6.QtWidgets import QFrame

from foxyface.config.ConfigManager import ConfigManager
from foxyface.ui.FoxyWindow import FoxyWindow
from foxyface.ui.qtcreator.ui_mediapipesettings import Ui_MediaPipeSettings
from foxyface.ui.widgets.SmoothingWidget import SmoothingWidget

_logger = logging.getLogger(__name__)


class MediaPipeSettingsWindow(FoxyWindow):
    def __init__(self, config_manager: ConfigManager):
        super().__init__()

        self.__config_manager = config_manager

        self.__ui = Ui_MediaPipeSettings()
        self.__ui.setupUi(self)

        self.__smoothing_widget = SmoothingWidget(has_rotations=True)
        self.__ui.horizontalLayout.addWidget(QFrame(frameShape=QFrame.Shape.VLine, frameShadow=QFrame.Shadow.Sunken))
        self.__ui.horizontalLayout.addWidget(self.__smoothing_widget)

        self.__ui.save_btn.clicked.connect(self.__save)

        self.__set_default_values()
        self.fit_to_content()
        self.__smoothing_widget.rows_changed.connect(self.fit_to_content)

        self.show()

    def __set_default_values(self):
        if not (platform.system() in ['Linux', 'Darwin']):
            self.__ui.try_gpu_cb.hide()

        self.__ui.enable_fps_limit_cb.setChecked(self.__config_manager.config.media_pipe.enable_fps_limit)
        self.__ui.max_fps_sp.setValue(self.__config_manager.config.media_pipe.fps_limit)

        self.__ui.try_gpu_cb.setChecked(self.__config_manager.config.media_pipe.try_use_gpu)
        self.__ui.mtc_sp.setValue(self.__config_manager.config.media_pipe.min_tracking_confidence)
        self.__ui.mfdc_sp.setValue(self.__config_manager.config.media_pipe.min_face_detection_confidence)
        self.__ui.mfpc_sp.setValue(self.__config_manager.config.media_pipe.min_face_presence_confidence)
        self.__smoothing_widget.set_smoothing(self.__config_manager.config.media_pipe.smoothing)

    def __save(self):
        try:
            self.__config_manager.config.media_pipe.enable_fps_limit = self.__ui.enable_fps_limit_cb.isChecked()
            self.__config_manager.config.media_pipe.fps_limit = self.__ui.max_fps_sp.value()

            self.__config_manager.config.media_pipe.try_use_gpu = self.__ui.try_gpu_cb.isChecked()
            self.__config_manager.config.media_pipe.min_tracking_confidence = self.__ui.mtc_sp.value()
            self.__config_manager.config.media_pipe.min_face_detection_confidence = self.__ui.mfdc_sp.value()
            self.__config_manager.config.media_pipe.min_face_presence_confidence = self.__ui.mfpc_sp.value()
            self.__config_manager.config.media_pipe.smoothing = self.__smoothing_widget.get_smoothing()

            self.__config_manager.write()
        except Exception:
            _logger.warning("Failed to save camera settings", exc_info=True, stack_info=True)
