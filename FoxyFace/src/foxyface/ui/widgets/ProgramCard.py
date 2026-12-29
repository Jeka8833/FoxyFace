from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from foxyface.ui.UiStyleUtil import CHECKBOX_SIZE, CHECKBOX_SPACING

# The text under a check box begins where the text of the check box begins
_INDENT: int = CHECKBOX_SIZE + CHECKBOX_SPACING
_DOT: int = 10
_DOT_MARGIN: int = (CHECKBOX_SIZE - _DOT) // 2


class Card(QFrame):
    """A frame that shows that the things inside belong together."""

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.setStyleSheet("#card { background: palette(base); border: 1px solid palette(mid); border-radius: 6px; }")


class ProgramCard(Card):
    """One program: a switch, the state in plain words, and everything that can be done with this program."""
    toggled = Signal(bool)
    check_clicked = Signal()

    def __init__(self, name: str, is_enabled: bool, check_text: str, settings: QWidget | None = None):
        super().__init__()

        self.__checkbox = QCheckBox(name)
        self.__checkbox.setChecked(is_enabled)
        self.__checkbox.setStyleSheet("font-weight: bold")
        self.__checkbox.toggled.connect(self.toggled)

        self.__dot = QWidget()
        self.__dot.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.__dot.setFixedSize(_DOT, _DOT)
        self.__status_lb = QLabel(wordWrap=True)
        self.__status_lb.setTextFormat(Qt.TextFormat.PlainText)
        self.__status_lb.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.__check_btn = QPushButton(check_text)
        self.__check_btn.clicked.connect(self.check_clicked)
        self.__check_btn.setVisible(False)

        status = QHBoxLayout()
        status.setContentsMargins(_DOT_MARGIN, 0, 0, 0)  # Under the middle of the check box
        status.setSpacing(_INDENT - _DOT - _DOT_MARGIN)
        status.addWidget(self.__dot)
        status.addWidget(self.__status_lb, 1)
        text = QVBoxLayout()
        text.addWidget(self.__checkbox)
        text.addLayout(status)
        self.__header = QHBoxLayout()
        self.__header.addLayout(text, 1)
        self.__header.addWidget(self.__check_btn)

        layout = QVBoxLayout(self)
        layout.addLayout(self.__header)

        if settings is not None:
            settings.setContentsMargins(_INDENT, 0, 0, 0)
            settings.setVisible(False)
            settings_btn = QPushButton("Settings", checkable=True)
            settings_btn.toggled.connect(settings.setVisible)
            self.__header.addWidget(settings_btn)
            layout.addWidget(settings)

        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)

    def add_button(self, text: str) -> QPushButton:
        button = QPushButton(text)
        self.__header.addWidget(button)
        return button

    def set_checked(self, is_enabled: bool):
        self.__checkbox.blockSignals(True)
        self.__checkbox.setChecked(is_enabled)
        self.__checkbox.blockSignals(False)

    def set_status(self, text: str, color: str | None, can_check: bool):
        """`color` is for the dot, None: a hollow dot."""
        self.__dot.setStyleSheet(f"border-radius: {_DOT // 2}px; border: 1px solid {color or 'palette(text)'}; "
                                 f"background: {color or 'transparent'}")
        self.__status_lb.setText(text)
        self.__check_btn.setVisible(can_check)
