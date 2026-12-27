from dataclasses import replace

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QMenu, QPushButton,
                               QVBoxLayout, QWidget)

from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.schemas.core.enums.GeneralBlendShapeEnumConfig import GeneralBlendShapeEnumConfig
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.postprocessing.calibration.ResponseOption import FilterType, ResponseOption
from foxyface.stream.router import RouterFrameEncoder
from foxyface.ui.widgets.CurveEditor import CurveEditor
from foxyface.ui.widgets.SignalPlot import SignalPlot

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
_FILTER_HINTS: dict[FilterType, str] = {
    FilterType.COMMON: "The smoothing from the Output window",
    FilterType.OFF: "No delay, but all trembling stays",
    FilterType.NOISE: "Removes small trembling, a blink stays fast",
    FilterType.ONE_EURO: "Smooths slow movements more than fast ones",
}


def get_option(config_manager: ConfigManager, shape: GeneralBlendShapeEnum) -> ResponseOption:
    return config_manager.config.processing.response.get(GeneralBlendShapeEnumConfig.from_original(shape),
                                                         ResponseOption())


def _set_options(config_manager: ConfigManager, options: dict[GeneralBlendShapeEnum, ResponseOption]):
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
    others_changed = Signal()  # The settings were copied to other blend shapes

    def __init__(self, shape: GeneralBlendShapeEnum, config_manager: ConfigManager):
        super().__init__()

        self.__shape = shape
        self.__config_manager = config_manager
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
                self.__filter_cb.addItem(filter_type.value, filter_type)
        self.__filter_cb.wheelEvent = self.__wheel_event
        self.__filter_cb.currentIndexChanged.connect(self.__save)

        self.__threshold_sp = self.__create_spin_box(
            0.001, 1.0, 0.005, "Movements smaller than this are trembling.\n"
                               "Hold your face still: 1.5 to 2 times the height of the gray line is a good value")
        self.__min_cutoff_sp = self.__create_spin_box(
            0.001, 100.0, 0.1, "In Hz. Smaller: less trembling when the face does not move, but more delay")
        self.__beta_sp = self.__create_spin_box(0.0, 100.0, 0.1, "Larger: less delay in fast movements")
        self.__derivative_cutoff_sp = self.__create_spin_box(
            0.001, 100.0, 0.1, "In Hz. How fast the filter notices that a movement has begun")
        self.__gain_sp = self.__create_spin_box(0.0, 10.0, 0.1, "Multiplies the angle. 1: as it is")

        self.__hint_lb = QLabel()
        self.__form = QFormLayout()
        self.__form.addRow("Filter:", self.__filter_cb)
        self.__form.addRow("", self.__hint_lb)
        self.__form.addRow("Threshold:", self.__threshold_sp)
        self.__form.addRow("Minimum cutoff:", self.__min_cutoff_sp)
        self.__form.addRow("Beta:", self.__beta_sp)
        self.__form.addRow("Derivative cutoff:", self.__derivative_cutoff_sp)
        self.__form.addRow("Sensitivity:", self.__gain_sp)
        self.__form.setRowVisible(self.__gain_sp, self.__is_rotation)

        self.__plot = SignalPlot()

        reset_btn = QPushButton("Reset")
        reset_btn.clicked.connect(self.__reset)
        copy_btn = QPushButton("Copy")
        copy_btn.setMenu(self.__create_copy_menu(copy_btn))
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

        layout = QVBoxLayout()
        layout.addLayout(header)
        layout.addWidget(self.__editor)
        layout.addStretch(1)
        return layout

    def __create_spin_box(self, minimum: float, maximum: float, step: float, tool_tip: str) -> QDoubleSpinBox:
        spin_box = QDoubleSpinBox(decimals=3, minimum=minimum, maximum=maximum, singleStep=step, toolTip=tool_tip)
        spin_box.setKeyboardTracking(False)
        spin_box.wheelEvent = self.__wheel_event
        spin_box.valueChanged.connect(self.__save)
        return spin_box

    def __create_copy_menu(self, parent: QWidget) -> QMenu:
        menu = QMenu(parent)
        name = self.__shape.name
        other = name.replace("Left", "Right") if "Left" in name else name.replace("Right", "Left")
        if other != name:
            menu.addAction(f"Filter and Curve to {other}" if not self.__is_rotation else f"Everything to {other}",
                           lambda: self.__copy_to_other(GeneralBlendShapeEnum[other]))
        menu.addAction("Filter to All Rotations" if self.__is_rotation else "Filter to All Blendshapes",
                       self.__copy_filter_to_all)
        return menu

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

    def add_value(self, before: float | None, after: float | None):
        if before is None or after is None:
            return
        self.__plot.add(before, after)
        if not self.__is_rotation:
            self.__editor.set_live((before, after))

    # ==== Changes ====

    def __refresh_state(self):
        filter_type = FilterType(self.__filter_cb.currentData())
        self.__hint_lb.setText(_FILTER_HINTS[filter_type])
        self.__form.setRowVisible(self.__threshold_sp, filter_type is FilterType.NOISE)
        for spin_box in (self.__min_cutoff_sp, self.__beta_sp, self.__derivative_cutoff_sp):
            self.__form.setRowVisible(spin_box, filter_type is FilterType.ONE_EURO)

        if not self.__is_rotation:
            points = self.__editor.get_points()
            name = next((name for name, curve in self.__curves.items() if curve == points), _CUSTOM)
            self.__curve_cb.blockSignals(True)
            self.__curve_cb.setCurrentText(name)
            self.__curve_cb.blockSignals(False)

    def __save(self):
        if self.__updating:
            return
        _set_options(self.__config_manager, {self.__shape: ResponseOption(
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
        _set_options(self.__config_manager, {self.__shape: ResponseOption()})
        self.reload()
        self.changed.emit()

    def __copy_to_other(self, other: GeneralBlendShapeEnum):
        _set_options(self.__config_manager, {other: replace(get_option(self.__config_manager, self.__shape))})
        self.others_changed.emit()

    def __copy_filter_to_all(self):
        source = get_option(self.__config_manager, self.__shape)
        owners = {RouterFrameEncoder.get_response_owner(shape) for shape in GeneralBlendShapeEnum}
        _set_options(self.__config_manager, {
            shape: replace(source, curve=option.curve, gain=option.gain)
            for shape, option in ((shape, get_option(self.__config_manager, shape)) for shape in owners)
            if RouterFrameEncoder.is_rotation(shape) == self.__is_rotation})
        self.others_changed.emit()

    @staticmethod
    def __wheel_event(event):
        event.ignore()  # The list is scrolled, not the value
