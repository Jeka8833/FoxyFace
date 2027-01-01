import logging
from threading import Event

from PySide6.QtCore import QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices, QShortcut
from PySide6.QtWidgets import QMainWindow, QToolButton

from foxyface.ui import HelpLinks, UiImageUtil

_logger = logging.getLogger(__name__)

_ICON_REFRESH_DELAY_MS: int = 1000

_HELP_SIZE: int = 18
_HELP_MARGIN: int = 8
_HELP_STYLE: str = f"""
    QToolButton {{
        background: palette(button);
        border: 1px solid palette(mid);
        border-radius: {_HELP_SIZE // 2}px;
        font-weight: bold;
    }}
    QToolButton:hover {{ background: #0067c0; border-color: #0067c0; color: white; }}
"""


class FoxyWindow(QMainWindow):
    close_event = Signal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.is_closed: Event = Event()

        self.close_event.connect(self.close)

        QShortcut(Qt.Key.Key_F1, self).activated.connect(self.open_help)
        self.help_button = self.__create_help_button()

        self.__apply_window_icon()

    def open_help(self):
        QDesktopServices.openUrl(QUrl(HelpLinks.get_window_page(type(self).__name__)))

    def fit_to_content(self):
        for widget in (self.centralWidget(), self):
            widget.layout().activate()
        size = self.minimumSizeHint()
        text_height = self.centralWidget().layout().totalMinimumHeightForWidth(size.width())
        size.setHeight(max(size.height(), text_height))
        self.setMinimumHeight(size.height())
        if not self.isMaximized() and not self.isFullScreen():
            self.resize(size)

    def resizeEvent(self, event, /):
        super().resizeEvent(event)
        self.__place_help_button()

    def showEvent(self, event, /):
        super().showEvent(event)
        self.__place_help_button()
        UiImageUtil.set_window_class_icon(int(self.winId()))
        QTimer.singleShot(_ICON_REFRESH_DELAY_MS, self, self.__apply_window_icon)

    def __apply_window_icon(self):
        icon = UiImageUtil.get_window_icon()
        if icon is not None:
            self.setWindowIcon(icon)

    def __create_help_button(self) -> QToolButton:
        button = QToolButton(self, text="?", toolTip="Help (F1)", focusPolicy=Qt.FocusPolicy.NoFocus)
        button.setFixedSize(_HELP_SIZE, _HELP_SIZE)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setStyleSheet(_HELP_STYLE)
        button.clicked.connect(self.open_help)
        return button

    def __place_help_button(self):
        if self.help_button.parentWidget() is self:
            self.help_button.move(self.width() - _HELP_SIZE - _HELP_MARGIN, _HELP_MARGIN)
            self.help_button.raise_()

    def closeEvent(self, event, /):
        self.is_closed.set()

        try:
            self.close_event.disconnect(self.close)
        except Exception:
            _logger.warning("Failed to disconnect close event", exc_info=True, stack_info=True)

        super().closeEvent(event)
