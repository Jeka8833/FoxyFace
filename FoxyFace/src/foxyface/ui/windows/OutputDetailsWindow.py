import logging

import blendshape_router as br
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFontDatabase, QGuiApplication
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QSplitter, QVBoxLayout, QWidget

from foxyface.pipline.RouterPipeline import RouterPipeline
from foxyface.ui.FoxyWindow import FoxyWindow

_logger = logging.getLogger(__name__)


class OutputDetailsWindow(FoxyWindow):
    """Counters and events of the library for a bug report."""

    def __init__(self, router_pipeline: RouterPipeline):
        super().__init__()

        self.__pipeline = router_pipeline
        self.__last_event = 0

        self.setWindowTitle("Output Details")
        self.resize(640, 520)

        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self.__state_te = QPlainTextEdit(readOnly=True)
        self.__state_te.setFont(font)
        self.__events_te = QPlainTextEdit(readOnly=True, placeholderText="Nothing has happened yet")
        self.__events_te.setFont(font)
        self.__events_te.setMaximumBlockCount(500)

        splitter = QSplitter(Qt.Orientation.Vertical)
        for title, text_edit in (("State", self.__state_te), ("Events", self.__events_te)):
            part = QWidget()
            part_layout = QVBoxLayout(part)
            part_layout.setContentsMargins(0, 0, 0, 0)
            part_layout.addWidget(QLabel(title))
            part_layout.addWidget(text_edit)
            splitter.addWidget(part)
        splitter.setSizes([280, 200])

        copy_btn = QPushButton("Copy Everything")
        copy_btn.clicked.connect(self.__copy)
        footer = QHBoxLayout()
        footer.addWidget(QLabel("Add this text to a bug report."), 1)
        footer.addWidget(copy_btn)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.addWidget(splitter, 1)
        layout.addLayout(footer)
        self.setCentralWidget(content)

        self.__timer = QTimer(self, interval=500)
        self.__timer.timeout.connect(self.__refresh)
        self.__timer.start()
        self.__refresh()

        self.show()

    def closeEvent(self, event, /):
        self.__timer.stop()
        super().closeEvent(event)

    def __copy(self):
        QGuiApplication.clipboard().setText(f"{self.__state_te.toPlainText()}\n\n{self.__events_te.toPlainText()}")

    def __refresh(self):
        try:
            if not self.__state_te.textCursor().hasSelection():  # Lets the user copy a part of the text
                scroll = self.__state_te.verticalScrollBar()
                position = scroll.value()
                self.__state_te.setPlainText(self.__pipeline.debug_text())
                scroll.setValue(position)

            self.__last_event, events = self.__pipeline.events_since(self.__last_event)
            for text in events:
                self.__events_te.appendPlainText(text)
        except br.RouterErrorException as e:  # A program can be closed at any moment
            _logger.info(f"Failed to refresh the details: {e.error.message}")
        except Exception:
            _logger.warning("Failed to refresh the details", exc_info=True, stack_info=True)
