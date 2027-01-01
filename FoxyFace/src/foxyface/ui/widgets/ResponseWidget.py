from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                               QWidget)

from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.schemas.core.enums.GeneralBlendShapeEnumConfig import GeneralBlendShapeEnumConfig
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.postprocessing.calibration.ResponseOption import FilterType, ResponseOption
from foxyface.stream.postprocessing.mixer.MixerFilterStream import MixerFilterStream
from foxyface.stream.router import RouterFrameEncoder
from foxyface.stream.router.RouterChain import get_smoothing
from foxyface.ui.widgets.CurveEditor import CurveEditor
from foxyface.ui.widgets.SignalPlot import SignalPlot

_FIELD_WIDTH: int = 150
_ONE_EURO_DECIMALS: int = 6

_CUSTOM: str = "Custom"
_CURVES: dict[str, list[list[float]]] = {  # For values from 0 to 1
    "Straight": [],
    "Dead Zone": [[0.0, 0.0], [0.15, 0.0], [1.0, 1.0]],
    "Fast Start": [[0.0, 0.0], [0.05, 0.224], [0.15, 0.387], [0.35, 0.592], [0.65, 0.806], [1.0, 1.0]],
    "Slow Start": [[0.0, 0.0], [0.25, 0.063], [0.5, 0.25], [0.75, 0.563], [1.0, 1.0]],
    "S-Curve": [[0.0, 0.0], [0.2, 0.104], [0.4, 0.352], [0.6, 0.648], [0.8, 0.896], [1.0, 1.0]],
    "Switch": [[0.0, 0.0], [0.45, 0.0], [0.55, 1.0], [1.0, 1.0]],
    "Inverted": [[0.0, 1.0], [1.0, 0.0]],
}
_FILTER_NAMES: dict[FilterType, str] = {
    FilterType.COMMON: "Network Smoothing",
    FilterType.OFF: "Off",
    FilterType.NOISE: "Noise Filter",
    FilterType.ONE_EURO: "One Euro",
}
_FILTER_HINTS: dict[FilterType, str] = {
    FilterType.COMMON: "Now: {level}. Set it in {route} Settings",
    FilterType.OFF: "No delay, but all trembling stays",
    FilterType.NOISE: "Cuts trembling, keeps blinks fast",
    FilterType.ONE_EURO: "Smooths slow movements",
}
_NO_SOURCE_HINT: str = "No source now"


def get_option(config_manager: ConfigManager, shape: GeneralBlendShapeEnum) -> ResponseOption:
    return config_manager.config.processing.response.get(GeneralBlendShapeEnumConfig.from_original(shape),
                                                         ResponseOption())


def set_options(config_manager: ConfigManager, options: dict[GeneralBlendShapeEnum, ResponseOption]):
    processing = config_manager.config.processing
    changed = {GeneralBlendShapeEnumConfig.from_original(shape): option for shape, option in options.items()}
    default = ResponseOption()
    # Other threads read the dictionary
    processing.response = {key: option for key, option in {**processing.response, **changed}.items()
                           if option != default}


def _get_curves(minimum: float) -> dict[str, list[list[float]]]:
    if minimum >= 0.0:
        return _CURVES
    # The other half is the same, turned around the middle
    curves = {name: [[-x, -y] for x, y in reversed(points) if x > 0.0] + points for name, points in _CURVES.items()}
    curves["Inverted"] = [[-1.0, 1.0], [1.0, -1.0]]
    return curves


class ResponseWidget(QWidget):
    """Edits the filter and the curve of a blend shape. Everything is applied at once."""
    changed = Signal()
    copy_clicked = Signal()

    def __init__(self, shape: GeneralBlendShapeEnum, config_manager: ConfigManager, mixer: MixerFilterStream):
        super().__init__()

        self.__shape = shape
        self.__config_manager = config_manager
        self.__mixer = mixer
        self.__is_rotation = RouterFrameEncoder.is_rotation(shape)
        self.__curves = _get_curves(shape.value.min_value)
        self.__updating = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        layout.addLayout(self.__create_filter(), 1)
        if not self.__is_rotation:
            layout.addLayout(self.__create_curve())

        self.reload()

    # ==== Creation ====

    def __create_filter(self) -> QVBoxLayout:
        self.__filter_cb = QComboBox()
        for filter_type in FilterType:
            if filter_type is not FilterType.NOISE or not self.__is_rotation:
                self.__filter_cb.addItem(_FILTER_NAMES[filter_type], filter_type)
        self.__filter_cb.wheelEvent = self.__wheel_event
        self.__filter_cb.currentIndexChanged.connect(self.__save)

        self.__threshold_sp = self.__create_spin_box(0.001, 1.0, 0.005)
        self.__min_cutoff_sp = self.__create_spin_box(0.001, 100.0, 0.1, " Hz", _ONE_EURO_DECIMALS)
        self.__beta_sp = self.__create_spin_box(0.0, 100.0, 0.1, decimals=_ONE_EURO_DECIMALS)
        self.__derivative_cutoff_sp = self.__create_spin_box(0.001, 100.0, 0.1, " Hz", _ONE_EURO_DECIMALS)
        self.__gain_sp = self.__create_spin_box(0.0, 10.0, 0.1)

        self.__hint_lb = QLabel()
        self.__form = QFormLayout(verticalSpacing=6)
        self.__add_row("Filter:", self.__filter_cb, self.__hint_lb)
        self.__threshold_row = self.__add_row(
            "Threshold:", self.__threshold_sp, QLabel("Smaller movements are trembling"),
            "Hold your face still: 1.5 to 2 times the height of the gray line is a good value")
        self.__one_euro_rows = (
            self.__add_row("Minimum cutoff:", self.__min_cutoff_sp, QLabel("Smaller: smoother, but slower"),
                           "Smaller: less trembling when the face does not move, but more delay"),
            self.__add_row("Beta:", self.__beta_sp, QLabel("Larger: fast moves lag less"),
                           "Larger: less delay in fast movements"),
            self.__add_row("Derivative cutoff:", self.__derivative_cutoff_sp, QLabel("Larger: reacts sooner"),
                           "Larger: the filter notices sooner that a movement has begun"))
        gain_row = self.__add_row("Sensitivity:", self.__gain_sp, QLabel("Multiplies the angle"), "1: the angle as it is")
        self.__form.setRowVisible(gain_row, self.__is_rotation)

        self.__plot = SignalPlot(self.__shape.value.min_value, self.__shape.value.max_value)

        reset_btn = QPushButton("Reset")
        reset_btn.clicked.connect(self.__reset)
        copy_btn = QPushButton("Copy to...")
        copy_btn.setToolTip("Select the blendshapes that get the same settings")
        copy_btn.clicked.connect(self.copy_clicked)
        buttons = QHBoxLayout()
        buttons.addWidget(reset_btn)
        buttons.addWidget(copy_btn)
        buttons.addStretch(1)

        layout = QVBoxLayout()
        layout.addLayout(self.__form)
        layout.addWidget(self.__plot, 1)
        layout.addLayout(buttons)
        return layout

    def __create_curve(self) -> QVBoxLayout:
        self.__curve_cb = QComboBox()
        self.__curve_cb.addItems([*self.__curves, _CUSTOM])
        self.__curve_cb.wheelEvent = self.__wheel_event
        self.__curve_cb.currentTextChanged.connect(self.__select_curve)

        self.__editor = CurveEditor(self.__shape.value.min_value, self.__shape.value.max_value)
        self.__editor.changed.connect(self.__save)

        header = QHBoxLayout()
        header.addWidget(QLabel("Curve:"))
        header.addWidget(self.__curve_cb, 1)
        help_lb = QLabel("Drag a point to move it, double click to add, right click to remove", wordWrap=True)
        help_lb.setFixedWidth(self.__editor.sizeHint().width())

        layout = QVBoxLayout()
        layout.addLayout(header)
        layout.addWidget(self.__editor)
        layout.addWidget(help_lb)
        layout.addStretch(1)
        return layout

    def __add_row(self, name: str, field: QWidget, hint_lb: QLabel, tool_tip: str = "") -> QWidget:
        field.setFixedWidth(_FIELD_WIDTH)

        row = QWidget(toolTip=tool_tip)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(field)
        layout.addWidget(hint_lb, 1)
        self.__form.addRow(name, row)
        return row

    def __create_spin_box(self, minimum: float, maximum: float, step: float, suffix: str = "",
                          decimals: int = 3) -> QDoubleSpinBox:
        spin_box = QDoubleSpinBox(decimals=decimals, minimum=minimum, maximum=maximum, singleStep=step, suffix=suffix)
        spin_box.setKeyboardTracking(False)
        spin_box.wheelEvent = self.__wheel_event
        spin_box.valueChanged.connect(self.__save)
        return spin_box

    # ==== For the window ====

    def reload(self):
        """Shows the settings from the config."""
        option = get_option(self.__config_manager, self.__shape)

        self.__updating = True
        try:
            self.__filter_cb.setCurrentIndex(max(0, self.__filter_cb.findData(option.filter)))
            self.__threshold_sp.setValue(option.noise_threshold)
            self.__min_cutoff_sp.setValue(option.min_cutoff)
            self.__beta_sp.setValue(option.beta)
            self.__derivative_cutoff_sp.setValue(option.derivative_cutoff)
            self.__gain_sp.setValue(option.gain)
            if not self.__is_rotation:
                self.__editor.set_points(option.curve)
        finally:
            self.__updating = False
        self.__refresh_state()

    def refresh_hint(self):
        filter_type = FilterType(self.__filter_cb.currentData())
        route = self.__mixer.current_routes.get(self.__shape)
        smoothing = get_smoothing(self.__config_manager.config, route)
        if filter_type is FilterType.COMMON and smoothing is None:
            self.__hint_lb.setText(_NO_SOURCE_HINT)
        else:
            self.__hint_lb.setText(_FILTER_HINTS[filter_type].format(
                level=smoothing.level if smoothing else "", route=route))

    def add_value(self, moment: float, input_value: float, output_value: float):
        self.__plot.add(moment, input_value, output_value)
        if not self.__is_rotation:
            self.__editor.set_live((input_value, output_value))

    # ==== Changes ====

    def __refresh_state(self):
        filter_type = FilterType(self.__filter_cb.currentData())
        self.refresh_hint()
        self.__form.setRowVisible(self.__threshold_row, filter_type is FilterType.NOISE)
        for row in self.__one_euro_rows:
            self.__form.setRowVisible(row, filter_type is FilterType.ONE_EURO)

        if not self.__is_rotation:
            points = self.__editor.get_points()
            name = next((name for name, curve in self.__curves.items() if curve == points), _CUSTOM)
            self.__curve_cb.blockSignals(True)
            self.__curve_cb.setCurrentText(name)
            self.__curve_cb.blockSignals(False)

    def __save(self):
        if self.__updating:
            return
        set_options(self.__config_manager, {self.__shape: ResponseOption(
            filter=FilterType(self.__filter_cb.currentData()),
            noise_threshold=self.__threshold_sp.value(),
            min_cutoff=self.__min_cutoff_sp.value(),
            beta=self.__beta_sp.value(),
            derivative_cutoff=self.__derivative_cutoff_sp.value(),
            curve=self.__editor.get_points() if not self.__is_rotation else [],
            gain=self.__gain_sp.value())})
        self.__refresh_state()
        self.changed.emit()

    def __select_curve(self, name: str):
        if name in self.__curves:
            self.__editor.set_points(self.__curves[name])
            self.__save()

    def __reset(self):
        set_options(self.__config_manager, {self.__shape: ResponseOption()})
        self.reload()
        self.changed.emit()

    @staticmethod
    def __wheel_event(event):
        event.ignore()  # The list is scrolled, not the value
