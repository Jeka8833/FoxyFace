from dataclasses import replace

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QFrame, QLabel, QVBoxLayout, QWidget

from foxyface.config.schemas.core.SmoothingConfig import SMOOTHING_PRESETS, SmoothingConfig, SmoothingLevel
from foxyface.stream.postprocessing.calibration.ResponseOption import FilterType

_TITLE_SIZE: int = 11
_MINIMUM_WIDTH: int = 130
_ONE_EURO_DECIMALS: int = 6

_LEVEL_TOOL_TIP: str = ("Less trembling, but a little more delay.\n"
                        "Blendshapes with their own filter in Manual Calibration do not use it")
_THRESHOLD_TOOL_TIP: str = "Smaller movements are trembling. Larger: less trembling, but small movements are lost"
_MIN_CUTOFF_TOOL_TIP: str = "Smaller: less trembling when the face does not move, but more delay"
_BETA_TOOL_TIP: str = "Larger: less delay in fast movements"
_DERIVATIVE_CUTOFF_TOOL_TIP: str = "Larger: the filter notices sooner that a movement has begun"


class SmoothingWidget(QWidget):
    rows_changed = Signal()

    def __init__(self, has_rotations: bool = False):
        super().__init__()

        self.__has_rotations = has_rotations

        self.__layout = QVBoxLayout(self)
        self.__layout.setContentsMargins(0, 0, 0, 0)

        self.__add_title("Smoothing")

        self.__level_cb = QComboBox()
        for level in SmoothingLevel:
            self.__level_cb.addItem(level.value, level)
        self.__add_field("Level:", self.__level_cb, _LEVEL_TOOL_TIP)

        self.__filter_cb = QComboBox()
        self.__filter_cb.addItem("Noise Filter", FilterType.NOISE)
        self.__filter_cb.addItem("One Euro", FilterType.ONE_EURO)
        self.__filter_row = self.__add_field("Filter:", self.__filter_cb)

        self.__threshold_sp = self.__create_spin_box(0.001, 1.0, 0.005)
        self.__threshold_row = self.__add_field("Threshold:", self.__threshold_sp, _THRESHOLD_TOOL_TIP)

        self.__min_cutoff_sp, self.__beta_sp, self.__derivative_cutoff_sp, self.__one_euro_rows = self.__add_one_euro()

        rotation_title = self.__add_title("Head and Eye Rotation")
        (self.__rotation_min_cutoff_sp, self.__rotation_beta_sp, self.__rotation_derivative_cutoff_sp,
         rotation_rows) = self.__add_one_euro()
        self.__rotation_rows = rotation_title + rotation_rows
        self.setMinimumWidth(rotation_title[0].sizeHint().width() if has_rotations else _MINIMUM_WIDTH)

        self.__layout.addStretch(1)

        self.__level = SmoothingLevel.LIGHT
        self.__level_cb.currentIndexChanged.connect(self.__change_level)
        self.__filter_cb.currentIndexChanged.connect(self.__update_visibility)
        self.set_smoothing(SmoothingConfig())

    def set_smoothing(self, smoothing: SmoothingConfig):
        self.__set_values(smoothing)

        self.__level = smoothing.level
        self.__level_cb.blockSignals(True)
        self.__level_cb.setCurrentIndex(self.__level_cb.findData(smoothing.level))
        self.__level_cb.blockSignals(False)
        self.__update_visibility()

    def get_smoothing(self) -> SmoothingConfig:
        return SmoothingConfig(
            level=SmoothingLevel(self.__level_cb.currentData()),
            filter=FilterType(self.__filter_cb.currentData()),
            noise_threshold=self.__threshold_sp.value(),
            min_cutoff=self.__min_cutoff_sp.value(),
            beta=self.__beta_sp.value(),
            derivative_cutoff=self.__derivative_cutoff_sp.value(),
            rotation_min_cutoff=self.__rotation_min_cutoff_sp.value(),
            rotation_beta=self.__rotation_beta_sp.value(),
            rotation_derivative_cutoff=self.__rotation_derivative_cutoff_sp.value())

    def __set_values(self, smoothing: SmoothingConfig):
        self.__filter_cb.setCurrentIndex(max(0, self.__filter_cb.findData(smoothing.filter)))
        self.__threshold_sp.setValue(smoothing.noise_threshold)
        self.__min_cutoff_sp.setValue(smoothing.min_cutoff)
        self.__beta_sp.setValue(smoothing.beta)
        self.__derivative_cutoff_sp.setValue(smoothing.derivative_cutoff)
        self.__rotation_min_cutoff_sp.setValue(smoothing.rotation_min_cutoff)
        self.__rotation_beta_sp.setValue(smoothing.rotation_beta)
        self.__rotation_derivative_cutoff_sp.setValue(smoothing.rotation_derivative_cutoff)

    def __change_level(self):
        previous, self.__level = self.__level, SmoothingLevel(self.__level_cb.currentData())

        if self.__level is SmoothingLevel.CUSTOM and previous in SMOOTHING_PRESETS:
            values = self.get_smoothing()
            if any(replace(values, level=level) == preset for level, preset in SMOOTHING_PRESETS.items()):
                self.__set_values(SMOOTHING_PRESETS[previous])

        self.__update_visibility()

    def __update_visibility(self):
        is_custom = self.__level is SmoothingLevel.CUSTOM
        filter_type = FilterType(self.__filter_cb.currentData())

        is_changed = False
        for widgets, is_visible in (
                (self.__filter_row, is_custom),
                (self.__threshold_row, is_custom and filter_type is FilterType.NOISE),
                (self.__one_euro_rows, is_custom and filter_type is FilterType.ONE_EURO),
                (self.__rotation_rows, is_custom and self.__has_rotations)):
            for widget in widgets:
                is_changed |= widget.isHidden() is is_visible
                widget.setVisible(is_visible)

        if is_changed:
            self.__layout.activate()
            self.rows_changed.emit()

    def __add_title(self, text: str) -> tuple[QWidget, ...]:
        title = QLabel(text, alignment=Qt.AlignmentFlag.AlignCenter)
        font = title.font()
        font.setPointSize(_TITLE_SIZE)
        title.setFont(font)
        line = QFrame(frameShape=QFrame.Shape.HLine, frameShadow=QFrame.Shadow.Sunken)

        self.__layout.addWidget(title)
        self.__layout.addWidget(line)
        return title, line

    def __add_field(self, name: str, field: QWidget, tool_tip: str = "") -> tuple[QWidget, ...]:
        label = QLabel(name, toolTip=tool_tip)
        field.setToolTip(tool_tip)

        self.__layout.addWidget(label)
        self.__layout.addWidget(field)
        return label, field

    def __add_one_euro(self) -> tuple[QDoubleSpinBox, QDoubleSpinBox, QDoubleSpinBox, tuple[QWidget, ...]]:
        min_cutoff_sp = self.__create_spin_box(0.001, 100.0, 0.1, " Hz", _ONE_EURO_DECIMALS)
        beta_sp = self.__create_spin_box(0.0, 100.0, 0.1, decimals=_ONE_EURO_DECIMALS)
        derivative_cutoff_sp = self.__create_spin_box(0.001, 100.0, 0.1, " Hz", _ONE_EURO_DECIMALS)
        rows = (*self.__add_field("Minimum cutoff:", min_cutoff_sp, _MIN_CUTOFF_TOOL_TIP),
                *self.__add_field("Beta:", beta_sp, _BETA_TOOL_TIP),
                *self.__add_field("Derivative cutoff:", derivative_cutoff_sp, _DERIVATIVE_CUTOFF_TOOL_TIP))
        return min_cutoff_sp, beta_sp, derivative_cutoff_sp, rows

    @staticmethod
    def __create_spin_box(minimum: float, maximum: float, step: float, suffix: str = "",
                          decimals: int = 3) -> QDoubleSpinBox:
        return QDoubleSpinBox(decimals=decimals, minimum=minimum, maximum=maximum, singleStep=step, suffix=suffix)
