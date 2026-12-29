import logging
from typing import Callable

import blendshape_router as br
from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import (QComboBox, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
                               QSpinBox, QVBoxLayout, QWidget)

from foxyface.config.ConfigManager import ConfigManager
from foxyface.pipline.RouterPipeline import (TARGET_NAMES, TARGET_OPTIONS, RouterPipeline, RouterTarget,
                                              RouterTargetState, RouterTargetStatus)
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

_ADDRESS_MODES: dict[str, dict[str, bool]] = {
    "Find automatically": {"auto_connect": True},
    "Use this address": {"auto_connect": False},
}
_IFACIALMOCAP_MODES: dict[str, dict[str, bool]] = {
    "On this computer": {"auto_connect": True, "other_device": False},
    "On another device": {"auto_connect": True, "other_device": True},
    "Use this address": {"auto_connect": False},
}


class RouterWindow(FoxyWindow):
    """The Output window. A beginner only reads it, everything else is one click deeper."""
    choose_clicked = Signal()

    def __init__(self, config_manager: ConfigManager, router_pipeline: RouterPipeline):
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
        header = QHBoxLayout()
        header.addWidget(self.__title_lb, 1)
        header.addWidget(self.help_button, alignment=Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)
        layout.addWidget(self.__hint_lb)
        layout.addLayout(self.__requests_layout)
        layout.addWidget(self.__create_program(RouterTarget.VRCHAT, "Check Avatar"))
        layout.addWidget(self.__create_program(RouterTarget.FOXYFACE, "Check", self.__create_foxyface_settings()))
        layout.addWidget(self.__create_program(RouterTarget.MEOWFACE, "Check", self.__create_meowface_settings()))
        layout.addWidget(self.__create_program(RouterTarget.BABBLE, "Check", self.__create_babble_settings()))
        layout.addWidget(self.__create_program(RouterTarget.IFACIALMOCAP, "Check",
                                               self.__create_ifacialmocap_settings()))
        layout.addWidget(self.__create_program(RouterTarget.LIVELINK, "Check", self.__create_livelink_settings()))
        self.__choose_btn = self.__cards[RouterTarget.VRCHAT].add_button("Choose Again")
        self.__choose_btn.clicked.connect(self.choose_clicked)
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

    def __create_program(self, target: RouterTarget, check_text: str, settings: QWidget | None = None) -> ProgramCard:
        option = TARGET_OPTIONS[target]
        card = ProgramCard(TARGET_NAMES[target], getattr(self.__config_manager.config.router, option), check_text,
                           settings)
        card.toggled.connect(lambda checked: self.__set_option(option, checked))
        card.check_clicked.connect(lambda: self.__open_check(target))
        self.__cards[target] = card
        return card

    def __create_foxyface_settings(self) -> QWidget:
        timeout_sp = QSpinBox(minimum=500, maximum=65535, singleStep=100, suffix=" ms",
                              value=self.__config_manager.config.socket.udp_read_timeout)
        timeout_sp.setToolTip("After this silence the other app thinks that the FoxyFace app is closed")

        def save():
            self.__config_manager.config.socket.udp_read_timeout = timeout_sp.value()
            self.__pipeline.apply_config()

        timeout_sp.editingFinished.connect(save)

        widget, form = self.__create_form()
        form.addRow("Address:", self.__create_address_edit(lambda: self.__config_manager.config.socket, ""))
        form.addRow("Read timeout:", timeout_sp)
        return widget

    def __create_meowface_settings(self) -> QWidget:
        widget, form = self.__create_form()
        form.addRow("Address:", self.__create_address_edit(lambda: self.__config_manager.config.router, "meowface_"))
        return widget

    def __create_address_edit(self, get_config: Callable[[], object], prefix: str,
                              modes: dict[str, dict[str, bool]] = _ADDRESS_MODES) -> QWidget:
        config = get_config()

        address_cb = QComboBox()
        address_cb.addItems(list(modes))
        address_cb.setCurrentText(next(name for name, options in modes.items() if all(
            getattr(config, f"{prefix}{option}") == value for option, value in options.items())))
        ip_le = QLineEdit(getattr(config, f"{prefix}ip"))
        port_sp = QSpinBox(minimum=1, maximum=65535, value=getattr(config, f"{prefix}port"))

        def update_state():
            for field in (ip_le, port_sp):
                field.setVisible(not modes[address_cb.currentText()]["auto_connect"])

        def save():
            update_state()
            config = get_config()
            for option, value in modes[address_cb.currentText()].items():
                setattr(config, f"{prefix}{option}", value)
            setattr(config, f"{prefix}ip", ip_le.text().strip())
            setattr(config, f"{prefix}port", port_sp.value())
            self.__pipeline.apply_config()

        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(address_cb)
        layout.addWidget(ip_le, 1)
        layout.addWidget(port_sp)
        layout.addStretch(0)

        update_state()
        address_cb.currentIndexChanged.connect(save)
        for field in (ip_le, port_sp):
            field.editingFinished.connect(save)
        return widget

    def __create_babble_settings(self) -> QWidget:
        widget, form = self.__create_form()
        form.addRow("Address:", self.__create_option_edit("babble_address"))
        return widget

    def __create_ifacialmocap_settings(self) -> QWidget:
        widget, form = self.__create_form()
        form.addRow("Address:", self.__create_address_edit(
            lambda: self.__config_manager.config.router, "ifacialmocap_", _IFACIALMOCAP_MODES))
        return widget

    def __create_livelink_settings(self) -> QWidget:
        widget, form = self.__create_form()
        form.addRow("Address:", self.__create_option_edit("livelink_address"))
        form.addRow("Subject name:", self.__create_option_edit("livelink_subject"))
        return widget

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
            self.__choose_btn.setVisible(bool(self.__pipeline.get_vrchat_conflicts()))

            for target, card in self.__cards.items():
                status = statuses[target]
                card.set_checked(getattr(self.__config_manager.config.router, TARGET_OPTIONS[target]))
                card.set_status(status.text, _COLORS[status.state], status.state is RouterTargetState.ACTIVE)
        except br.RouterErrorException as e:  # A program can be closed at any moment
            _logger.info(f"Failed to refresh the output window: {e.error.message}")
        except Exception:
            _logger.warning("Failed to refresh the output window", exc_info=True, stack_info=True)

    def __refresh_title(self, statuses: dict[RouterTarget, RouterTargetStatus]):
        states = {status.state for status in statuses.values()}
        active = []
        for target in RouterTarget:
            if statuses[target].state is RouterTargetState.ACTIVE:
                names = {self.__pipeline.get_program_name(connection)
                         for connection in self.__pipeline.get_connections(target)} - {None}
                active += [f"the {name} app" for name in sorted(names)] or [f"an app with the {TARGET_NAMES[target]}"]

        if active:
            title = f"Connected to {', '.join(dict.fromkeys(active))}"
            hint = ("Everything works by itself, this window can be closed." if self.__pipeline.has_face() else
                    "But the FoxyFace app does not see a face now. Look at the camera, or check its preview.")
        elif RouterTargetState.ERROR in states:
            title = "Something does not work"
            hint = "See the protocol with the red dot."
        elif RouterTargetState.WAITING in states:
            title = "Looking for an app"
            hint = "Just start the app that you need. The FoxyFace app finds it and connects by itself."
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
            text_lb = QLabel(f"An app on another computer ({request.ip}) wants to get your face through the "
                             f"{TARGET_NAMES[request.target]}")
            text_lb.setWordWrap(True)
            layout.addWidget(text_lb, 1)
            allow_btn = QPushButton("Allow")
            allow_btn.clicked.connect(lambda _=False, ip=request.ip: self.__pipeline.allow_device(ip))
            layout.addWidget(allow_btn)
            self.__requests_layout.addWidget(card)
