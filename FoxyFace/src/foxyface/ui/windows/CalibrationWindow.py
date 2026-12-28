import logging
import threading
import time

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QSizePolicy, QSpacerItem

from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.schemas.core.MediaPipeConfig import MediaPipeConfig
from foxyface.config.schemas.core.ProcessingConfig import ProcessingConfig
from foxyface.pipline.ProcessingPipeline import ProcessingPipeline
from foxyface.stream.postprocessing.BlendShapeCache import BlendShapeCache
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.router.ResponsePreview import ResponsePreview
from foxyface.ui.FoxyWindow import FoxyWindow
from foxyface.ui.qtcreator.ui_CalibrationSettings import Ui_CalibrationWindow
from foxyface.ui.widgets.CalibrationWidget import CalibrationWidget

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

_logger = logging.getLogger(__name__)


class CalibrationWindow(FoxyWindow):
    update_statistic_event: Signal = Signal(object, object, object)

    def __init__(self, config_manager: ConfigManager, processing_pipeline: ProcessingPipeline):
        super().__init__()

        self.__config_manager = config_manager
        self.__processing_pipeline = processing_pipeline
        self.__response_preview = ResponsePreview()
        self.__calibrated_cache = BlendShapeCache(ttl=1.0)

        self.__ui = Ui_CalibrationWindow()
        self.__ui.setupUi(self)

        self.__calibration_widgets: dict[GeneralBlendShapeEnum, CalibrationWidget] = dict[
            GeneralBlendShapeEnum, CalibrationWidget]()
        self.__last_label_update_time: int = time.perf_counter_ns()
        self.__set_default_values()

        self.__ui.reset_head_center_btn.clicked.connect(self.__reset_head_center)
        self.__ui.full_reset_btn.clicked.connect(self.__full_reset)
        self.__ui.save_btn.clicked.connect(self.__save)

        self.update_statistic_event.connect(self.__update_statistic_value)

        self.show()

        self.__thread = threading.Thread(target=self.__statistic_loop, daemon=True, name="Statistic Thread")
        self.__thread.start()

    def closeEvent(self, event, /):
        super().closeEvent(event)

        for widget in self.__calibration_widgets.values():
            widget.close()

    def __reset_head_center(self):
        default = MediaPipeConfig().head_rotation_transformation
        self.__config_manager.config.media_pipe.head_rotation_transformation = default
        self.__save()

    def __full_reset(self):
        self.__config_manager.config.processing = ProcessingConfig()
        self.__save()
        self.__reload_responses()

    def __save(self):
        self.__config_manager.write()

    def __reload_responses(self):
        for widget in self.__calibration_widgets.values():
            widget.reload_response()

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

        for calibration_widget in self.__calibration_widgets.values():
            calibration_widget.response_copied.connect(self.__reload_responses)

    def __statistic_loop(self):
        while not self.is_closed.is_set():
            try:
                input_blendshapes = {}
                try:
                    frame = self.__processing_pipeline.ui_stream_input.poll(timeout=1.0)
                    input_blendshapes = frame.blend_shapes
                except TimeoutError:
                    pass

                calibrated_blendshapes = {}
                output_blendshapes = {}
                try:
                    frames = self.__processing_pipeline.ui_stream_output.flush(timeout=1.0)
                    for frame in frames:
                        self.__calibrated_cache.put(frame)
                    calibrated_blendshapes = self.__calibrated_cache.get()

                    outputs = self.__response_preview.calculate(frames, self.__config_manager.config)
                    output_blendshapes = {shape: outputs[shape] for shape in calibrated_blendshapes if
                                          shape in outputs}
                except TimeoutError:
                    pass

                self.update_statistic_event.emit(input_blendshapes, calibrated_blendshapes, output_blendshapes)
            except InterruptedError:
                return
            except Exception:
                _logger.warning("Error in statistic thread", exc_info=True, stack_info=True)

    def __update_statistic_value(self, input_values: dict[GeneralBlendShapeEnum, float],
                                 calibrated_values: dict[GeneralBlendShapeEnum, float],
                                 output_values: dict[GeneralBlendShapeEnum, float]):
        update_label = time.perf_counter_ns() - self.__last_label_update_time > 250_000_000

        if update_label:
            self.__last_label_update_time = time.perf_counter_ns()

        for key, widget in self.__calibration_widgets.items():
            widget.update_value(update_label, input_values.get(key), calibrated_values.get(key),
                                output_values.get(key))
