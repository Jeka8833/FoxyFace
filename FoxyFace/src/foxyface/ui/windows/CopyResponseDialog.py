from dataclasses import replace

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPushButton, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from foxyface.config.ConfigManager import ConfigManager
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.postprocessing.calibration.ResponseOption import ResponseOption
from foxyface.stream.router import RouterFrameEncoder
from foxyface.ui.widgets.ResponseWidget import get_option, set_options

_SHAPE_ROLE: Qt.ItemDataRole = Qt.ItemDataRole.UserRole


def _get_name(shape: GeneralBlendShapeEnum) -> str:
    return ", ".join(item.name for item in RouterFrameEncoder.get_response_shapes(shape))


def _get_other_side(shape: GeneralBlendShapeEnum) -> GeneralBlendShapeEnum | None:
    name = shape.name
    other = name.replace("Left", "Right") if "Left" in name else name.replace("Right", "Left")
    return GeneralBlendShapeEnum.__members__.get(other) if other != name else None


class CopyResponseDialog(QDialog):
    copied = Signal()

    def __init__(self, parent: QWidget, source: GeneralBlendShapeEnum,
                 groups: dict[str, list[GeneralBlendShapeEnum]], config_manager: ConfigManager):
        super().__init__(parent)

        self.__source = source
        self.__config_manager = config_manager
        self.__is_rotation = RouterFrameEncoder.is_rotation(source)
        self.__items: dict[GeneralBlendShapeEnum, QTreeWidgetItem] = {}

        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle("Copy Settings")
        self.resize(420, 560)

        self.__filter_chb = QCheckBox("Filter", checked=True)
        self.__other_chb = QCheckBox("Sensitivity" if self.__is_rotation else "Curve", checked=True)
        what = QHBoxLayout()
        what.addWidget(QLabel("What:"))
        what.addWidget(self.__filter_chb)
        what.addWidget(self.__other_chb)
        what.addStretch(1)

        self.__tree = QTreeWidget(headerHidden=True)
        self.__tree.viewport().setBackgroundRole(QPalette.ColorRole.Window)
        self.__create_items(groups)

        selection = QHBoxLayout()
        other_side = _get_other_side(source)
        if other_side in self.__items:
            other_side_btn = QPushButton(f"Select {other_side.name}")
            other_side_btn.clicked.connect(lambda: self.__select_one(other_side))
            selection.addWidget(other_side_btn)
        all_btn = QPushButton("Select All")
        all_btn.clicked.connect(lambda: self.__select_all(Qt.CheckState.Checked))
        none_btn = QPushButton("Clear")
        none_btn.clicked.connect(lambda: self.__select_all(Qt.CheckState.Unchecked))
        selection.addWidget(all_btn)
        selection.addWidget(none_btn)
        selection.addStretch(1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.__copy_btn = buttons.addButton("Copy", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.accepted.connect(self.__copy)
        buttons.rejected.connect(self.reject)

        title_lb = QLabel(f"Copy from {_get_name(source)}")
        title_lb.setStyleSheet("font-weight: bold")
        layout = QVBoxLayout(self)
        layout.addWidget(title_lb)
        layout.addLayout(what)
        layout.addWidget(QLabel("To:"))
        layout.addWidget(self.__tree, 1)
        layout.addLayout(selection)
        layout.addWidget(buttons)

        self.__tree.itemChanged.connect(self.__update_button)
        self.__filter_chb.toggled.connect(self.__update_button)
        self.__other_chb.toggled.connect(self.__update_button)
        self.__update_button()

    def __create_items(self, groups: dict[str, list[GeneralBlendShapeEnum]]):
        for group_name, shapes in groups.items():
            targets = [shape for shape in shapes if self.__can_get(shape)]
            if not targets:
                continue

            group = QTreeWidgetItem(self.__tree, [group_name])
            group.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsAutoTristate)
            for shape in targets:
                is_changed = get_option(self.__config_manager, shape) != ResponseOption()
                item = QTreeWidgetItem(group, [_get_name(shape) + (" (Changed)" if is_changed else "")])
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(0, Qt.CheckState.Unchecked)
                item.setData(0, _SHAPE_ROLE, shape.name)
                self.__items[shape] = item
            group.setExpanded(True)

    def __can_get(self, shape: GeneralBlendShapeEnum) -> bool:
        return (shape is not self.__source and RouterFrameEncoder.get_response_owner(shape) is shape
                and RouterFrameEncoder.is_rotation(shape) == self.__is_rotation
                and shape.value.min_value == self.__source.value.min_value
                and shape.value.max_value == self.__source.value.max_value)

    def __get_selected(self) -> list[GeneralBlendShapeEnum]:
        return [shape for shape, item in self.__items.items() if item.checkState(0) == Qt.CheckState.Checked]

    def __select_one(self, shape: GeneralBlendShapeEnum):
        self.__items[shape].setCheckState(0, Qt.CheckState.Checked)
        self.__tree.scrollToItem(self.__items[shape])

    def __select_all(self, state: Qt.CheckState):
        for item in self.__items.values():
            item.setCheckState(0, state)

    def __update_button(self):
        count = len(self.__get_selected())
        self.__copy_btn.setText(f"Copy to {count} Selected" if count else "Copy")
        self.__copy_btn.setEnabled(count > 0 and (self.__filter_chb.isChecked() or self.__other_chb.isChecked()))

    def __copy(self):
        source = get_option(self.__config_manager, self.__source)
        values = {}
        if self.__filter_chb.isChecked():
            values |= {"filter": source.filter, "noise_threshold": source.noise_threshold,
                       "min_cutoff": source.min_cutoff, "beta": source.beta,
                       "derivative_cutoff": source.derivative_cutoff}
        if self.__other_chb.isChecked():
            values |= {"gain": source.gain} if self.__is_rotation else {"curve": source.curve}

        set_options(self.__config_manager, {shape: replace(get_option(self.__config_manager, shape), **values)
                                            for shape in self.__get_selected()})
        self.copied.emit()
        self.accept()
