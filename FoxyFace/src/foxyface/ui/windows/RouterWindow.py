import logging

import blendshape_router as br
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QPlainTextEdit, QPushButton, QSpinBox, QSplitter, QTabWidget, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.schemas.core.RouterConfig import SmoothingLevel
from foxyface.pipline.RouterPipeline import RouterPipeline, RouterTarget, RouterTargetState
from foxyface.ui.FoxyWindow import FoxyWindow

_logger = logging.getLogger(__name__)

_COLORS: dict[RouterTargetState, str] = {
    RouterTargetState.OFF: "gray",
    RouterTargetState.WAITING: "gray",
    RouterTargetState.ACTIVE: "#2e9e44",
    RouterTargetState.PAUSED: "#c98a00",
    RouterTargetState.ERROR: "#d03030",
}

_PROGRAMS: dict[br.Protocol, str] = {
    br.Protocol.VRCHAT: "VRChat",
    br.Protocol.IFACIALMOCAP: "iFacialMocap",
    br.Protocol.MEOWFACE: "VRCFaceTracking, MeowFace module",
    br.Protocol.FOXYFACE: "VRCFaceTracking, FoxyFace module",
    br.Protocol.LIVELINK: "Unreal Engine",
    br.Protocol.BABBLE: "Project Babble module",
}


class RouterWindow(FoxyWindow):
    def __init__(self, config_manager: ConfigManager, router_pipeline: RouterPipeline):
        super().__init__()

        self.__config_manager = config_manager
        self.__pipeline = router_pipeline

        self.__status_labels: dict[RouterTarget, QLabel] = {}
        self.__shown_requests: list | None = None

        self.__connection: br.ConnectionInfo | None = None
        self.__outputs: list[br.Output] = []
        self.__testing: br.Output | None = None
        self.__updating = False
        self.__last_event = 0

        self.setWindowTitle("Output")
        self.resize(640, 560)

        self.__tabs = QTabWidget()
        self.__tabs.addTab(self.__create_programs_tab(), "Programs")
        self.__tabs.addTab(self.__create_check_tab(), "Check")
        self.__tabs.addTab(self.__create_details_tab(), "Details")
        self.__tabs.currentChanged.connect(self.__refresh)
        self.setCentralWidget(self.__tabs)

        self.__timer = QTimer(self, interval=500)
        self.__timer.timeout.connect(self.__refresh)
        self.__timer.start()
        self.__refresh()

        self.show()

    def closeEvent(self, event, /):
        self.__timer.stop()
        self.__stop_test()
        super().closeEvent(event)

    # ==== Programs ====

    def __create_programs_tab(self) -> QWidget:
        config = self.__config_manager.config.router

        programs = QGridLayout()
        programs.setColumnStretch(1, 1)
        programs.setVerticalSpacing(12)
        self.__add_program(programs, RouterTarget.VRCHAT, "VRChat, ChilloutVR", "vrchat")
        self.__add_program(programs, RouterTarget.VRCFT, "VRCFaceTracking", "vrcft")
        self.__add_program(programs, RouterTarget.IFACIALMOCAP, "Warudo, iFacialMocap", "ifacialmocap")
        self.__add_program(programs, RouterTarget.LIVELINK, "Unreal Engine", "livelink")

        smoothing_cb = QComboBox()
        for level in SmoothingLevel:
            smoothing_cb.addItem(level.value, level)
        smoothing_cb.setCurrentIndex(smoothing_cb.findData(config.smoothing))
        smoothing_cb.setToolTip("Less trembling of the face, but a little more delay")
        smoothing_cb.currentIndexChanged.connect(
            lambda: self.__set_option("smoothing", SmoothingLevel(smoothing_cb.currentData())))
        smoothing = QHBoxLayout()
        smoothing.addWidget(QLabel("Smoothing:"))
        smoothing.addWidget(smoothing_cb)
        smoothing.addStretch(1)

        self.__requests_layout = QVBoxLayout()

        options = self.__create_more_options()
        options.setVisible(False)
        options_btn = QPushButton("More options", checkable=True)
        options_btn.toggled.connect(options.setVisible)

        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(QLabel("Programs are found automatically. Just start the one that you need."))
        layout.addLayout(programs)
        layout.addLayout(self.__requests_layout)
        layout.addLayout(smoothing)
        layout.addWidget(options_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(options)
        layout.addStretch(1)
        return tab

    def __add_program(self, layout: QGridLayout, target: RouterTarget, name: str, option: str):
        checkbox = self.__create_option_checkbox(name, option)
        label = QLabel()
        label.setWordWrap(True)
        self.__status_labels[target] = label

        row = layout.rowCount()
        layout.addWidget(checkbox, row, 0)
        layout.addWidget(label, row, 1)

    def __create_more_options(self) -> QWidget:
        config = self.__config_manager.config.router
        socket_config = self.__config_manager.config.socket

        # VRCFaceTracking
        auto_connect_cb = QCheckBox("Find automatically")
        auto_connect_cb.setChecked(socket_config.auto_connect)
        ip_le = QLineEdit(socket_config.ip)
        port_sp = QSpinBox(minimum=1, maximum=65535, value=socket_config.port)
        timeout_sp = QSpinBox(minimum=500, maximum=65535, singleStep=100, value=socket_config.udp_read_timeout,
                              suffix=" ms")
        timeout_sp.setToolTip("After this silence VRCFaceTracking thinks that FoxyFace is closed")

        def save_socket():
            ip_le.setEnabled(not auto_connect_cb.isChecked())
            port_sp.setEnabled(not auto_connect_cb.isChecked())
            socket_config = self.__config_manager.config.socket
            socket_config.auto_connect = auto_connect_cb.isChecked()
            socket_config.ip = ip_le.text().strip()
            socket_config.port = port_sp.value()
            socket_config.udp_read_timeout = timeout_sp.value()
            self.__pipeline.apply_config()

        ip_le.setEnabled(not socket_config.auto_connect)
        port_sp.setEnabled(not socket_config.auto_connect)
        auto_connect_cb.toggled.connect(save_socket)
        for field in (ip_le, port_sp, timeout_sp):
            field.editingFinished.connect(save_socket)

        address = QHBoxLayout()
        address.addWidget(auto_connect_cb)
        address.addWidget(ip_le, 1)
        address.addWidget(port_sp)

        # iFacialMocap
        device_cb = QComboBox()
        device_cb.addItem("On this computer", False)
        device_cb.addItem("On another device", True)
        device_cb.setCurrentIndex(device_cb.findData(config.ifacialmocap_other_device))
        device_cb.currentIndexChanged.connect(
            lambda: self.__set_option("ifacialmocap_other_device", device_cb.currentData()))

        babble = QHBoxLayout()
        babble.addWidget(self.__create_option_checkbox("Send", "babble"))
        babble.addWidget(self.__create_option_edit("babble_address"), 1)
        babble_status = QLabel()
        self.__status_labels[RouterTarget.BABBLE] = babble_status

        widget = QWidget()
        form = QFormLayout(widget)
        form.addRow("VRCFaceTracking:", address)
        form.addRow("VRCFaceTracking read timeout:", timeout_sp)
        form.addRow("iFacialMocap receiver:", device_cb)
        form.addRow("Unreal Engine address:", self.__create_option_edit("livelink_address"))
        form.addRow("Unreal Engine subject:", self.__create_option_edit("livelink_subject"))
        form.addRow("Project Babble module:", babble)
        form.addRow("", babble_status)
        return widget

    def __create_option_checkbox(self, text: str, option: str) -> QCheckBox:
        checkbox = QCheckBox(text)
        checkbox.setChecked(getattr(self.__config_manager.config.router, option))
        checkbox.toggled.connect(lambda checked: self.__set_option(option, checked))
        return checkbox

    def __create_option_edit(self, option: str) -> QLineEdit:
        edit = QLineEdit(getattr(self.__config_manager.config.router, option))
        edit.editingFinished.connect(lambda: self.__set_option(option, edit.text().strip()))
        return edit

    def __set_option(self, option: str, value: object):
        if getattr(self.__config_manager.config.router, option) != value:
            setattr(self.__config_manager.config.router, option, value)
            self.__pipeline.apply_config()

    def __refresh_programs(self):
        for target, status in self.__pipeline.get_statuses().items():
            label = self.__status_labels[target]
            label.setText(status.text)
            label.setStyleSheet(f"color: {_COLORS[status.state]}")

        requests = self.__pipeline.get_requests()
        if requests == self.__shown_requests:
            return
        self.__shown_requests = requests

        while (item := self.__requests_layout.takeAt(0)) is not None:
            item.widget().deleteLater()
        for request in requests:
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(QLabel(f"{request.name} on another computer, {request.ip}"), 1)
            allow_btn = QPushButton("Allow")
            allow_btn.clicked.connect(lambda _=False, ip=request.ip: self.__pipeline.allow_device(ip))
            layout.addWidget(allow_btn)
            self.__requests_layout.addWidget(row)

    # ==== Check ====

    def __create_check_tab(self) -> QWidget:
        self.__connection_cb = QComboBox()
        self.__connection_cb.currentIndexChanged.connect(self.__select_connection)
        self.__check_status_lb = QLabel()
        self.__check_status_lb.setWordWrap(True)

        self.__filter_le = QLineEdit(placeholderText="Search")
        self.__filter_le.textChanged.connect(self.__apply_filter)

        self.__tree = QTreeWidget()
        self.__tree.setHeaderLabels(["Parameter", "State"])
        self.__tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.__tree.header().setStretchLastSection(False)
        self.__tree.itemChanged.connect(self.__item_changed)

        self.__test_btn = QPushButton("Test")
        self.__test_btn.clicked.connect(self.__test_selected)
        self.__works_btn = QPushButton("Works, Next")
        self.__works_btn.clicked.connect(lambda: self.__answer(True))
        self.__broken_btn = QPushButton("Doesn't Work, Next")
        self.__broken_btn.setToolTip("Turns the parameter off for this avatar")
        self.__broken_btn.clicked.connect(lambda: self.__answer(False))
        self.__stop_btn = QPushButton("Stop")
        self.__stop_btn.clicked.connect(self.__stop_test)
        buttons = QHBoxLayout()
        for button in (self.__test_btn, self.__works_btn, self.__broken_btn, self.__stop_btn):
            buttons.addWidget(button)

        self.__disable_mode_cb = QComboBox()
        self.__disable_mode_cb.addItem("Other parameters repeat its movement", br.DisableMode.REPLACE.name)
        self.__disable_mode_cb.addItem("Its movement disappears", br.DisableMode.REMOVE.name)

        self.__solver_mode_cb = QComboBox()
        self.__solver_mode_cb.addItem("Closest face, smooth", br.SolverMode.SMOOTH.name)
        self.__solver_mode_cb.addItem("Closest face, exact", br.SolverMode.EXACT.name)
        self.__solver_mode_cb.addItem("Every parameter by itself", br.SolverMode.GRAPH.name)
        self.__solver_mode_cb.activated.connect(self.__solver_mode_changed)

        form = QFormLayout()
        form.addRow("When a parameter is off:", self.__disable_mode_cb)
        form.addRow("Calculation:", self.__solver_mode_cb)

        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(self.__connection_cb)
        layout.addWidget(self.__check_status_lb)
        layout.addWidget(self.__filter_le)
        layout.addWidget(self.__tree, 1)
        layout.addLayout(buttons)
        layout.addLayout(form)
        return tab

    def __refresh_check(self):
        connections = self.__pipeline.get_connections()
        shown = [self.__connection_cb.itemData(i) for i in range(self.__connection_cb.count())]
        if shown != [connection.id for connection in connections]:
            current = self.__connection_cb.currentData()
            self.__connection_cb.blockSignals(True)
            self.__connection_cb.clear()
            for connection in connections:
                name = "ChilloutVR" if connection.name.startswith("ChilloutVR") else _PROGRAMS.get(
                    connection.protocol, connection.protocol.name)
                self.__connection_cb.addItem(f"{name} ({connection.address})", connection.id)
            self.__connection_cb.setCurrentIndex(max(self.__connection_cb.findData(current), 0 if connections else -1))
            self.__connection_cb.blockSignals(False)

        current = self.__connection_cb.currentData()
        connection = next((connection for connection in connections if connection.id == current), None)
        old = self.__connection
        if (old is None or connection is None or old.id != connection.id or old.avatar_id != connection.avatar_id):
            self.__testing = None  # The library stops the test together with the avatar
        self.__connection = connection

        self.__refresh_tree()

    def __select_connection(self):
        self.__stop_test()
        self.__refresh_check()

    def __refresh_tree(self):
        connection = self.__connection
        outputs = self.__pipeline.get_outputs(connection) if connection is not None else []
        disabled = {item.output: item for item in
                    self.__pipeline.get_disabled(connection)} if connection is not None else {}

        self.__updating = True
        try:
            if outputs != self.__outputs:
                self.__outputs = outputs
                self.__tree.clear()
                self.__tree.addTopLevelItems([self.__create_item(output) for output in outputs])
                self.__apply_filter()

            for row, output in enumerate(outputs):
                self.__refresh_item(self.__tree.topLevelItem(row), output, disabled.get(output.name))
        finally:
            self.__updating = False

        if connection is None:
            status = "Nothing is connected yet, see the tab Programs."
        elif self.__testing is not None:
            status = f"Look at the face: does \"{br.output_info(self.__testing).name}\" move?"
        elif not outputs:
            status = "There is nothing to check: VRCFaceTracking moves the avatar, or it has no face tracking."
        else:
            status = f"{len(outputs)} parameters, {len(disabled)} are off. Remove a check mark to turn one off."
        self.__check_status_lb.setText(status)

        self.__test_btn.setEnabled(bool(outputs))
        for button in (self.__works_btn, self.__broken_btn, self.__stop_btn):
            button.setEnabled(self.__testing is not None)
        self.__solver_mode_cb.setEnabled(connection is not None)
        if connection is not None and not self.__solver_mode_cb.view().isVisible():
            self.__solver_mode_cb.setCurrentIndex(
                self.__solver_mode_cb.findData(self.__pipeline.get_solver_mode(connection).name))

    @staticmethod
    def __create_item(output: br.Output) -> QTreeWidgetItem:
        info = br.output_info(output)
        item = QTreeWidgetItem([info.name, ""])
        # An output like "cheek puff - cheek suck" has two sides that can be turned off one by one.
        # A rotation has the same parameters on both sides.
        if info.upper and info.lower and set(info.upper).isdisjoint(info.lower):
            for part, parameters in ((br.OutputPart.UPPER, info.upper), (br.OutputPart.LOWER, info.lower)):
                names = ", ".join(parameter.name.replace("_", " ").capitalize() for parameter in parameters)
                child = QTreeWidgetItem([names, ""])
                child.setToolTip(0, names)
                child.setData(0, Qt.ItemDataRole.UserRole, part.name)
                item.addChild(child)
        return item

    def __refresh_item(self, item: QTreeWidgetItem, output: br.Output, disabled):
        part = disabled.part if disabled is not None else None
        for i in range(item.childCount()):
            child = item.child(i)
            is_off = part in (br.OutputPart.WHOLE.name, child.data(0, Qt.ItemDataRole.UserRole))
            child.setCheckState(0, Qt.CheckState.Unchecked if is_off else Qt.CheckState.Checked)

        if part is None:
            state = Qt.CheckState.Checked
        elif part == br.OutputPart.WHOLE.name:
            state = Qt.CheckState.Unchecked
        else:
            state = Qt.CheckState.PartiallyChecked
        item.setCheckState(0, state)
        item.setText(1, "Testing" if output == self.__testing else "" if part is None
                     else "Off" if part == br.OutputPart.WHOLE.name else "Half")

    def __apply_filter(self):
        text = self.__filter_le.text().strip().lower()
        for row in range(self.__tree.topLevelItemCount()):
            item = self.__tree.topLevelItem(row)
            item.setHidden(text not in item.text(0).lower())

    def __item_changed(self, item: QTreeWidgetItem, column: int):
        if self.__updating or column != 0:
            return

        parent = item.parent() or item
        output = self.__outputs[self.__tree.indexOfTopLevelItem(parent)]
        if item is parent:
            part = None if item.checkState(0) == Qt.CheckState.Checked else br.OutputPart.WHOLE
        else:
            off = [br.OutputPart[parent.child(i).data(0, Qt.ItemDataRole.UserRole)] for i in range(parent.childCount())
                   if parent.child(i).checkState(0) == Qt.CheckState.Unchecked]
            part = None if not off else off[0] if len(off) == 1 else br.OutputPart.WHOLE
        self.__set_disabled(output, part)
        QTimer.singleShot(0, self, self.__refresh)  # Not inside the signal of an item that can be deleted

    def __set_disabled(self, output: br.Output, part: br.OutputPart | None):
        if self.__connection is not None:
            self.__pipeline.set_disabled(self.__connection, output, part,
                                         br.DisableMode[self.__disable_mode_cb.currentData()])

    def __solver_mode_changed(self):
        if self.__connection is not None:
            self.__pipeline.set_solver_mode(self.__connection, br.SolverMode[self.__solver_mode_cb.currentData()])

    def __test_selected(self):
        item = self.__tree.currentItem()
        if item is None:
            self.__test_from(0)
        else:
            self.__test_from(self.__tree.indexOfTopLevelItem(item.parent() or item))

    def __test_from(self, row: int):
        """Tests the first visible output from this row that is on: an output that is off cannot be tested."""
        disabled = {item.output for item in self.__pipeline.get_disabled(self.__connection)
                    if item.part == br.OutputPart.WHOLE.name} if self.__connection is not None else set()
        for i in range(row, len(self.__outputs)):
            if self.__tree.topLevelItem(i).isHidden() or self.__outputs[i].name in disabled:
                continue
            try:
                self.__pipeline.start_test(self.__connection.id, self.__outputs[i])
            except br.RouterErrorException as e:
                _logger.info(f"Failed to test {self.__outputs[i].name}: {e.error.message}")
                continue
            self.__testing = self.__outputs[i]
            self.__tree.setCurrentItem(self.__tree.topLevelItem(i))
            self.__refresh_tree()
            return
        self.__stop_test()

    def __stop_test(self):
        if self.__testing is not None and self.__connection is not None:
            self.__pipeline.stop_test(self.__connection.id)
        self.__testing = None
        self.__refresh_tree()

    def __answer(self, works: bool):
        if self.__testing not in self.__outputs:
            self.__stop_test()
            return

        row = self.__outputs.index(self.__testing)
        if not works:
            self.__set_disabled(self.__testing, br.OutputPart.WHOLE)
        self.__test_from(row + 1)

    # ==== Details ====

    def __create_details_tab(self) -> QWidget:
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self.__debug_te = QPlainTextEdit(readOnly=True)
        self.__debug_te.setFont(font)
        self.__events_te = QPlainTextEdit(readOnly=True)
        self.__events_te.setFont(font)
        self.__events_te.setMaximumBlockCount(500)

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.__debug_te)
        splitter.addWidget(self.__events_te)
        splitter.setSizes([360, 200])
        return splitter

    def __refresh_details(self):
        if not self.__debug_te.textCursor().hasSelection():  # Lets the user copy the text
            scroll = self.__debug_te.verticalScrollBar()
            position = scroll.value()
            self.__debug_te.setPlainText(self.__pipeline.debug_text())
            scroll.setValue(position)

        self.__last_event, events = self.__pipeline.events_since(self.__last_event)
        for text in events:
            self.__events_te.appendPlainText(text)

    def __refresh(self):
        try:
            match self.__tabs.currentIndex():
                case 0:
                    self.__refresh_programs()
                case 1:
                    self.__refresh_check()
                case 2:
                    self.__refresh_details()
        except br.RouterErrorException as e:  # A program can be closed at any moment
            _logger.info(f"Failed to refresh the output window: {e.error.message}")
        except Exception:
            _logger.warning("Failed to refresh the output window", exc_info=True, stack_info=True)
