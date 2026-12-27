import logging
from typing import Callable

import blendshape_router as br
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (QComboBox, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
                               QSpinBox, QVBoxLayout, QWidget)

from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.schemas.core.RouterConfig import SmoothingLevel
from foxyface.pipline.RouterPipeline import (TARGET_NAMES, VRCFT_TARGETS, RouterPipeline, RouterTarget,
                                              RouterTargetState, RouterTargetStatus, get_program_name)
from foxyface.stream.postprocessing.calibration.ResponseOption import FilterType
from foxyface.ui.FoxyWindow import FoxyWindow
from foxyface.ui.widgets.ProgramCard import Card, ProgramCard
from foxyface.ui.windows.OutputCheckWindow import OutputCheckWindow
from foxyface.ui.windows.OutputDetailsWindow import OutputDetailsWindow

_logger = logging.getLogger(__name__)

_COLORS: dict[RouterTargetState, str | None] = {
    RouterTargetState.OFF: None,
    RouterTargetState.WAITING: None,
    RouterTargetState.ACTIVE: "#2e9e44",
    RouterTargetState.PAUSED: "#c98a00",
    RouterTargetState.ERROR: "#d03030",
}


class RouterWindow(FoxyWindow):
    """The Output window. A beginner only reads it, everything else is one click deeper."""

    def __init__(self, config_manager: ConfigManager, router_pipeline: RouterPipeline,
                 open_calibration: Callable[[], None]):
        super().__init__()

        self.__config_manager = config_manager
        self.__pipeline = router_pipeline

        self.__cards: dict[RouterTarget, ProgramCard] = {}
        self.__shown_requests: list | None = None
        self.__check_window: OutputCheckWindow | None = None
        self.__details_window: OutputDetailsWindow | None = None

        self.setWindowTitle("Output")
        self.resize(580, 640)

        self.__title_lb = QLabel()
        self.__title_lb.setStyleSheet("font-size: 14pt")
        self.__title_lb.setWordWrap(True)
        self.__hint_lb = QLabel()
        self.__hint_lb.setWordWrap(True)
        self.__requests_layout = QVBoxLayout()

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(self.__title_lb)
        layout.addWidget(self.__hint_lb)
        layout.addLayout(self.__requests_layout)
        layout.addWidget(self.__create_program(RouterTarget.VRCHAT, "vrchat", "Check Avatar"))
        layout.addWidget(self.__create_program(RouterTarget.VRCFT, "vrcft", "Check", self.__create_vrcft_settings()))
        layout.addWidget(self.__create_program(RouterTarget.BABBLE, "babble", "Check", self.__create_babble_settings()))
        layout.addWidget(self.__create_program(RouterTarget.IFACIALMOCAP, "ifacialmocap", "Check",
                                               self.__create_ifacialmocap_settings()))
        layout.addWidget(self.__create_program(RouterTarget.LIVELINK, "livelink", "Check",
                                               self.__create_livelink_settings()))
        layout.addWidget(self.__create_smoothing(open_calibration))
        layout.addStretch(1)

        details_btn = QPushButton("Details for a Bug Report")
        details_btn.clicked.connect(self.__open_details)
        footer = QHBoxLayout()
        footer.addStretch(1)
        footer.addWidget(details_btn)
        layout.addLayout(footer)

        scroll = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
        scroll.setWidget(content)
        self.setCentralWidget(scroll)

        self.__timer = QTimer(self, interval=500)
        self.__timer.timeout.connect(self.__refresh)
        self.__timer.start()
        self.__refresh()

        self.show()

    def closeEvent(self, event, /):
        self.__timer.stop()
        for window in (self.__check_window, self.__details_window):
            if window is not None and not window.is_closed.is_set():
                window.close()
        super().closeEvent(event)

    # ==== Creation ====

    def __create_program(self, target: RouterTarget, option: str, check_text: str,
                         settings: QWidget | None = None) -> ProgramCard:
        card = ProgramCard(TARGET_NAMES[target], getattr(self.__config_manager.config.router, option), check_text, settings)
        card.toggled.connect(lambda checked: self.__set_option(option, checked))
        card.check_clicked.connect(lambda: self.__open_check(target))
        self.__cards[target] = card
        return card

    def __create_vrcft_settings(self) -> QWidget:
        config = self.__config_manager.config.socket

        address_cb = QComboBox()
        address_cb.addItem("Find automatically", True)
        address_cb.addItem("Use this address", False)
        address_cb.setCurrentIndex(address_cb.findData(config.auto_connect))
        ip_le = QLineEdit(config.ip)
        port_sp = QSpinBox(minimum=1, maximum=65535, value=config.port)
        timeout_sp = QSpinBox(minimum=500, maximum=65535, singleStep=100, value=config.udp_read_timeout, suffix=" ms")
        timeout_sp.setToolTip("After this silence VRCFaceTracking thinks that FoxyFace is closed")

        def update_state():
            for field in (ip_le, port_sp):
                field.setVisible(not address_cb.currentData())

        def save():
            update_state()
            config = self.__config_manager.config.socket
            config.auto_connect = address_cb.currentData()
            config.ip = ip_le.text().strip()
            config.port = port_sp.value()
            config.udp_read_timeout = timeout_sp.value()
            self.__pipeline.apply_config()

        update_state()
        address_cb.currentIndexChanged.connect(save)
        for field in (ip_le, port_sp, timeout_sp):
            field.editingFinished.connect(save)

        address = QHBoxLayout()
        address.addWidget(address_cb)
        address.addWidget(ip_le, 1)
        address.addWidget(port_sp)
        address.addStretch(0)

        widget, form = self.__create_form()
        form.addRow("Address:", address)
        form.addRow("Read timeout:", timeout_sp)
        return widget

    def __create_babble_settings(self) -> QWidget:
        widget, form = self.__create_form()
        form.addRow("Address:", self.__create_option_edit("babble_address"))
        return widget

    def __create_ifacialmocap_settings(self) -> QWidget:
        device_cb = QComboBox()
        device_cb.addItem("On this computer", False)
        device_cb.addItem("On another device", True)
        device_cb.setCurrentIndex(device_cb.findData(self.__config_manager.config.router.ifacialmocap_other_device))
        device_cb.currentIndexChanged.connect(
            lambda: self.__set_option("ifacialmocap_other_device", device_cb.currentData()))

        widget, form = self.__create_form()
        form.addRow("The program is:", device_cb)
        return widget

    def __create_livelink_settings(self) -> QWidget:
        widget, form = self.__create_form()
        form.addRow("Address:", self.__create_option_edit("livelink_address"))
        form.addRow("Subject name:", self.__create_option_edit("livelink_subject"))
        return widget

    def __create_smoothing(self, open_calibration: Callable[[], None]) -> QWidget:
        smoothing_cb = QComboBox()
        for level in SmoothingLevel:
            smoothing_cb.addItem(level.value, level)
        smoothing_cb.setCurrentIndex(smoothing_cb.findData(self.__config_manager.config.router.smoothing))
        smoothing_cb.currentIndexChanged.connect(
            lambda: self.__set_option("smoothing", SmoothingLevel(smoothing_cb.currentData())))

        self.__smoothing_lb = QLabel()
        self.__smoothing_lb.setWordWrap(True)
        fine_tuning_btn = QPushButton("Fine Tuning")
        fine_tuning_btn.setToolTip("Own filter and curve for every part of the face, in Manual Calibration")
        fine_tuning_btn.clicked.connect(open_calibration)

        name_lb = QLabel("Smoothing")
        name_lb.setStyleSheet("font-weight: bold")

        card = Card()
        layout = QHBoxLayout(card)
        layout.addWidget(name_lb)
        layout.addWidget(smoothing_cb)
        layout.addWidget(self.__smoothing_lb, 1)
        layout.addWidget(fine_tuning_btn)
        return card

    @staticmethod
    def __create_form() -> tuple[QWidget, QFormLayout]:
        widget = QWidget()
        form = QFormLayout(widget)
        form.setContentsMargins(0, 0, 0, 0)
        return widget, form

    def __create_option_edit(self, option: str) -> QLineEdit:
        edit = QLineEdit(getattr(self.__config_manager.config.router, option))
        edit.editingFinished.connect(lambda: self.__set_option(option, edit.text().strip()))
        return edit

    # ==== Actions ====

    def __set_option(self, option: str, value: object):
        if getattr(self.__config_manager.config.router, option) != value:
            setattr(self.__config_manager.config.router, option, value)
            self.__pipeline.apply_config()

    def __open_check(self, target: RouterTarget):
        if self.__check_window is not None and not self.__check_window.is_closed.is_set():
            self.__check_window.close()
        self.__check_window = OutputCheckWindow(self.__pipeline, TARGET_NAMES[target], (target,))

    def __open_details(self):
        if self.__details_window is None or self.__details_window.is_closed.is_set():
            self.__details_window = OutputDetailsWindow(self.__pipeline)
        else:
            self.__details_window.activateWindow()

    # ==== Refresh ====

    def __refresh(self):
        try:
            statuses = self.__pipeline.get_statuses()
            self.__refresh_title(statuses)
            self.__refresh_requests()

            for target, card in self.__cards.items():
                status = statuses[target]
                card.set_status(status.text, _COLORS[status.state], status.state is RouterTargetState.ACTIVE)

            config = self.__config_manager.config
            own_filters = sum(option.filter is not FilterType.COMMON for option in config.processing.response.values())
            if own_filters:
                self.__smoothing_lb.setText(f"Blendshapes with an own filter: {own_filters}")
            elif config.router.smoothing == SmoothingLevel.OFF:
                self.__smoothing_lb.setText("Turn it on if the face trembles")
            else:
                self.__smoothing_lb.setText("Less trembling, a little more delay")
        except br.RouterErrorException as e:  # A program can be closed at any moment
            _logger.info(f"Failed to refresh the output window: {e.error.message}")
        except Exception:
            _logger.warning("Failed to refresh the output window", exc_info=True, stack_info=True)

    def __refresh_title(self, statuses: dict[RouterTarget, RouterTargetStatus]):
        states = {status.state for status in statuses.values()}
        active = []
        for target in RouterTarget:
            if statuses[target].state is not RouterTargetState.ACTIVE:
                continue
            if target in VRCFT_TARGETS:  # Their connections have the names of the modules
                active.append("VRCFaceTracking")
            else:
                active += sorted({get_program_name(connection) for connection
                                  in self.__pipeline.get_connections(target)})

        if active:
            title = f"Connected to {', '.join(dict.fromkeys(active))}"
            hint = ("Everything works by itself, this window can be closed." if self.__pipeline.has_face() else
                    "But FoxyFace does not see a face now. Look at the camera, or check its preview.")
        elif RouterTargetState.ERROR in states:
            title = "Something does not work"
            hint = "See the protocol with the red dot."
        elif RouterTargetState.WAITING in states:
            title = "Looking for a program"
            hint = "Just start the program that you need. FoxyFace finds it and connects by itself."
        else:
            title = "Everything is off"
            hint = "Turn on the protocol that you need."
        self.__title_lb.setText(title)
        self.__hint_lb.setText(hint)

    def __refresh_requests(self):
        requests = self.__pipeline.get_requests()
        if requests == self.__shown_requests:
            return
        self.__shown_requests = requests

        while (item := self.__requests_layout.takeAt(0)) is not None:
            item.widget().deleteLater()
        for request in requests:
            card = Card()
            layout = QHBoxLayout(card)
            text_lb = QLabel(f"{request.name} on another computer ({request.ip}) wants to get the face")
            text_lb.setTextFormat(Qt.TextFormat.PlainText)  # The name comes from the network
            text_lb.setWordWrap(True)
            layout.addWidget(text_lb, 1)
            allow_btn = QPushButton("Allow")
            allow_btn.clicked.connect(lambda _=False, ip=request.ip: self.__pipeline.allow_device(ip))
            layout.addWidget(allow_btn)
            self.__requests_layout.addWidget(card)
