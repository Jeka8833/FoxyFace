import logging
import threading
import time
from collections import deque
from dataclasses import dataclass

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QSizePolicy, QSpacerItem, QWidget

from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.schemas.core.MediaPipeConfig import MediaPipeConfig
from foxyface.config.schemas.core.ProcessingConfig import ProcessingConfig
from foxyface.config.schemas.core.RouterConfig import RouterConfig, SmoothingLevel
from foxyface.pipline.ProcessingPipeline import ProcessingPipeline
from foxyface.stream.postprocessing.BlendShapeCache import BlendShapeCache
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.router.ResponsePreview import ResponsePreview
from foxyface.ui.FoxyWindow import FoxyWindow
from foxyface.ui.qtcreator.ui_CalibrationSettings import Ui_CalibrationWindow
from foxyface.ui.widgets.CalibrationWidget import CalibrationWidget
from foxyface.ui.windows.CopyResponseDialog import CopyResponseDialog

_head_global: list[GeneralBlendShapeEnum] = [GeneralBlendShapeEnum.HeadPitch, GeneralBlendShapeEnum.HeadRoll,
                                             GeneralBlendShapeEnum.HeadYaw, GeneralBlendShapeEnum.HeadX,
                                             GeneralBlendShapeEnum.HeadY, GeneralBlendShapeEnum.HeadZ]

_head_upper: list[GeneralBlendShapeEnum] = [GeneralBlendShapeEnum.BrowDownLeft, GeneralBlendShapeEnum.BrowDownRight,
                                            GeneralBlendShapeEnum.BrowInnerUp, GeneralBlendShapeEnum.BrowOuterUpLeft,
                                            GeneralBlendShapeEnum.BrowOuterUpRight, GeneralBlendShapeEnum.EyeBlinkLeft,
                                            GeneralBlendShapeEnum.EyeBlinkRight, GeneralBlendShapeEnum.EyeSquintLeft,
                                            GeneralBlendShapeEnum.EyeSquintRight, GeneralBlendShapeEnum.EyeWideLeft,
                                            GeneralBlendShapeEnum.EyeWideRight, GeneralBlendShapeEnum.EyeXLeft,
                                            GeneralBlendShapeEnum.EyeXRight, GeneralBlendShapeEnum.EyeYLeft,
                                            GeneralBlendShapeEnum.EyeYRight]

_head_bottom: list[GeneralBlendShapeEnum] = [GeneralBlendShapeEnum.CheekPuffLeft, GeneralBlendShapeEnum.CheekPuffRight,
                                             GeneralBlendShapeEnum.CheekSuckLeft, GeneralBlendShapeEnum.CheekSuckRight,
                                             GeneralBlendShapeEnum.JawOpen, GeneralBlendShapeEnum.JawForward,
                                             GeneralBlendShapeEnum.JawLeft, GeneralBlendShapeEnum.JawRight,
                                             GeneralBlendShapeEnum.NoseSneerLeft, GeneralBlendShapeEnum.NoseSneerRight,
                                             GeneralBlendShapeEnum.MouthFunnel, GeneralBlendShapeEnum.MouthPucker,
                                             GeneralBlendShapeEnum.MouthLeft, GeneralBlendShapeEnum.MouthRight,
                                             GeneralBlendShapeEnum.MouthRollUpper, GeneralBlendShapeEnum.MouthRollLower,
                                             GeneralBlendShapeEnum.MouthRaiserUpper,
                                             GeneralBlendShapeEnum.MouthRaiserLower, GeneralBlendShapeEnum.MouthClosed,
                                             GeneralBlendShapeEnum.MouthSmileLeft,
                                             GeneralBlendShapeEnum.MouthSmileRight,
                                             GeneralBlendShapeEnum.MouthFrownLeft,
                                             GeneralBlendShapeEnum.MouthFrownRight,
                                             GeneralBlendShapeEnum.MouthDimpleLeft,
                                             GeneralBlendShapeEnum.MouthDimpleRight,
                                             GeneralBlendShapeEnum.MouthUpperUpLeft,
                                             GeneralBlendShapeEnum.MouthUpperUpRight,
                                             GeneralBlendShapeEnum.MouthLowerDownLeft,
                                             GeneralBlendShapeEnum.MouthLowerDownRight,
                                             GeneralBlendShapeEnum.MouthPressLeft,
                                             GeneralBlendShapeEnum.MouthPressRight,
                                             GeneralBlendShapeEnum.MouthStretchLeft,
                                             GeneralBlendShapeEnum.MouthStretchRight, GeneralBlendShapeEnum.TongueOut,
                                             GeneralBlendShapeEnum.TongueUp, GeneralBlendShapeEnum.TongueDown,
                                             GeneralBlendShapeEnum.TongueLeft, GeneralBlendShapeEnum.TongueRight,
                                             GeneralBlendShapeEnum.TongueRoll, GeneralBlendShapeEnum.TongueBendDown,
                                             GeneralBlendShapeEnum.TongueCurlUp, GeneralBlendShapeEnum.TongueSquish,
                                             GeneralBlendShapeEnum.TongueFlat, GeneralBlendShapeEnum.TongueTwistLeft,
                                             GeneralBlendShapeEnum.TongueTwistRight, GeneralBlendShapeEnum.CheekPuff,
                                             GeneralBlendShapeEnum.CheekSquintLeft,
                                             GeneralBlendShapeEnum.CheekSquintRight]

_REFRESH_INTERVAL_MS: int = 16

_logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class _Sample:
    time: float
    inputs: dict[GeneralBlendShapeEnum, float]
    calibrated: dict[GeneralBlendShapeEnum, float]
    outputs: dict[GeneralBlendShapeEnum, float]


class CalibrationWindow(FoxyWindow):
    def __init__(self, config_manager: ConfigManager, processing_pipeline: ProcessingPipeline):
        super().__init__()

        self.__config_manager = config_manager
        self.__processing_pipeline = processing_pipeline
        self.__response_preview = ResponsePreview()
        self.__calibrated_cache = BlendShapeCache(ttl=1.0)

        self.__ui = Ui_CalibrationWindow()
        self.__ui.setupUi(self)
        self.__ui.tabWidget.setCornerWidget(self.help_button)

        self.__calibration_widgets: dict[GeneralBlendShapeEnum, CalibrationWidget] = dict[
            GeneralBlendShapeEnum, CalibrationWidget]()
        self.__last_label_update_time: int = time.perf_counter_ns()
        self.__samples: deque[_Sample] = deque(maxlen=256)
        self.__set_default_values()
        self.__create_smoothing()

        self.__ui.reset_head_center_btn.clicked.connect(self.__reset_head_center)
        self.__ui.full_reset_btn.clicked.connect(self.__full_reset)
        self.__ui.save_btn.clicked.connect(self.__save)

        self.__refresh_timer = QTimer(self, singleShot=True, interval=_REFRESH_INTERVAL_MS,
                                      timerType=Qt.TimerType.PreciseTimer)
        self.__refresh_timer.timeout.connect(self.__refresh)
        self.__refresh_timer.start()

        self.show()

        self.__thread = threading.Thread(target=self.__statistic_loop, daemon=True, name="Statistic Thread")
        self.__thread.start()

    def closeEvent(self, event, /):
        super().closeEvent(event)

        self.__refresh_timer.stop()

        for widget in self.__calibration_widgets.values():
            widget.close()

    def __reset_head_center(self):
        default = MediaPipeConfig().head_rotation_transformation
        self.__config_manager.config.media_pipe.head_rotation_transformation = default
        self.__save()

    def __full_reset(self):
        self.__config_manager.config.processing = ProcessingConfig()
        self.__config_manager.config.router.smoothing = RouterConfig().smoothing
        self.__save()
        self.__update_smoothing()
        self.__reload_responses()

    def __save(self):
        self.__config_manager.write()

    def __reload_responses(self):
        for widget in self.__calibration_widgets.values():
            widget.reload_response()

    def __create_smoothing(self):
        self.__smoothing_cb = QComboBox()
        for level in SmoothingLevel:
            self.__smoothing_cb.addItem(level.value, level)
        self.__update_smoothing()
        self.__smoothing_cb.currentIndexChanged.connect(self.__changed_smoothing)

        smoothing = QWidget(toolTip="Less trembling of the whole face, but a little more delay.\n"
                                    "Blendshapes with their own filter do not use it")
        layout = QHBoxLayout(smoothing)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Global Smoothing:"))
        layout.addWidget(self.__smoothing_cb)
        self.__ui.footer_layout.insertWidget(2, smoothing)
        self.__ui.footer_layout.insertStretch(3)

    def __changed_smoothing(self):
        self.__config_manager.config.router.smoothing = SmoothingLevel(self.__smoothing_cb.currentData())
        self.__reload_responses()

    def __update_smoothing(self):
        smoothing = self.__config_manager.config.router.smoothing
        self.__smoothing_cb.setCurrentIndex(self.__smoothing_cb.findData(smoothing))

    def __open_copy(self, shape: GeneralBlendShapeEnum):
        dialog = CopyResponseDialog(self, shape, {"Head Upper": _head_upper, "Head Bottom": _head_bottom,
                                                  "Head Global": _head_global}, self.__config_manager)
        dialog.copied.connect(self.__reload_responses)
        dialog.open()

    def __set_default_values(self):
        for enu in _head_global:
            calibration_widget = CalibrationWidget(enu, self.__config_manager, self.__processing_pipeline.mixer)

            self.__ui.head_global_container.addWidget(calibration_widget)
            self.__calibration_widgets[enu] = calibration_widget
        self.__ui.head_global_container.addSpacerItem(
            QSpacerItem(20, 20, QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding))

        _head_upper.sort(key=lambda element: element.name)
        for enu in _head_upper:
            calibration_widget = CalibrationWidget(enu, self.__config_manager, self.__processing_pipeline.mixer)

            self.__ui.head_upper_container.addWidget(calibration_widget)
            self.__calibration_widgets[enu] = calibration_widget
        self.__ui.head_upper_container.addSpacerItem(
            QSpacerItem(20, 20, QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding))

        _head_bottom.sort(key=lambda element: element.name)
        for enu in _head_bottom:
            calibration_widget = CalibrationWidget(enu, self.__config_manager, self.__processing_pipeline.mixer)

            self.__ui.head_bottom_container.addWidget(calibration_widget)
            self.__calibration_widgets[enu] = calibration_widget
        self.__ui.head_bottom_container.addSpacerItem(
            QSpacerItem(20, 20, QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding))

        for enu, calibration_widget in self.__calibration_widgets.items():
            calibration_widget.copy_clicked.connect(lambda shape=enu: self.__open_copy(shape))

    def __statistic_loop(self):
        while not self.is_closed.is_set():
            try:
                input_blendshapes = {}
                try:
                    frame = self.__processing_pipeline.ui_stream_input.poll(timeout=1.0)
                    input_blendshapes = frame.blend_shapes
                except TimeoutError:
                    pass

                try:
                    for frame in self.__processing_pipeline.ui_stream_output.flush(timeout=1.0):
                        self.__calibrated_cache.put(frame)

                        outputs = self.__response_preview.calculate([frame], self.__config_manager.config)
                        self.__samples.append(_Sample(
                            frame.timestamp_ns / 1e9, input_blendshapes, frame.blend_shapes,
                            {shape: outputs[shape] for shape in self.__calibrated_cache.get() if shape in outputs}))
                except TimeoutError:
                    self.__samples.append(_Sample(time.perf_counter(), input_blendshapes, {}, {}))
            except InterruptedError:
                return
            except Exception:
                _logger.warning("Error in statistic thread", exc_info=True, stack_info=True)

    def __refresh(self):
        try:
            samples = []
            while self.__samples:
                samples.append(self.__samples.popleft())

            if samples:
                self.__show_samples(samples)
        finally:
            self.__refresh_timer.start()

    def __show_samples(self, samples: list[_Sample]):
        update_label = time.perf_counter_ns() - self.__last_label_update_time > 250_000_000

        if update_label:
            self.__last_label_update_time = time.perf_counter_ns()

        last = samples[-1]
        for key, widget in self.__calibration_widgets.items():
            if widget.isVisible():
                widget.update_value(update_label, last.inputs.get(key), last.outputs.get(key))

        for sample in samples:
            for key, value in sample.calibrated.items():
                if key in sample.outputs:
                    self.__calibration_widgets[key].add_measurement(sample.time, value, sample.outputs[key])
