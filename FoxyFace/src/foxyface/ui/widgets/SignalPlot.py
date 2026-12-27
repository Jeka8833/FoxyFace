import time
from collections import deque

from PySide6.QtCore import QPointF, QRectF, QSize
from PySide6.QtGui import QColor, QPainter, QPalette, QPen, QPolygonF
from PySide6.QtWidgets import QSizePolicy, QWidget

# The colors of the palette depend on Windows and are not always visible on this background
AFTER_COLOR: QColor = QColor("#3b8eea")

_SECONDS: float = 5.0
_MINIMUM_SPAN: float = 0.05  # So small trembling looks small when nothing else moves


class SignalPlot(QWidget):
    """The last seconds of a value before and after its filter and curve."""

    def __init__(self):
        super().__init__()

        self.__values: deque[tuple[float, float, float]] = deque(maxlen=2000)  # Time, before, after
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def sizeHint(self, /):
        return QSize(260, 110)

    def minimumSizeHint(self, /):
        return QSize(120, 80)

    def add(self, before: float, after: float):
        now = time.perf_counter()
        self.__values.append((now, before, after))
        while self.__values[0][0] < now - _SECONDS:
            self.__values.popleft()
        self.update()

    def paintEvent(self, event, /):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        painter.fillRect(self.rect(), palette.brush(QPalette.ColorRole.Base))

        before_color = QColor(palette.color(QPalette.ColorRole.Text))
        before_color.setAlphaF(0.45)

        line = self.fontMetrics().height()
        painter.setPen(before_color)
        painter.drawText(6, line, "Before")
        painter.setPen(AFTER_COLOR)
        painter.drawText(12 + self.fontMetrics().horizontalAdvance("Before"), line, "After")
        if len(self.__values) < 2:
            return

        numbers = [number for _, before, after in self.__values for number in (before, after)]
        middle = (min(numbers) + max(numbers)) / 2.0
        span = max(max(numbers) - min(numbers), _MINIMUM_SPAN)
        area = QRectF(self.rect()).adjusted(6, line + 8, -6, -6)
        now = self.__values[-1][0]

        def to_screen(moment: float, value: float) -> QPointF:
            return QPointF(area.right() - (now - moment) / _SECONDS * area.width(),
                           area.center().y() - (value - middle) / span * area.height())

        painter.setPen(palette.color(QPalette.ColorRole.Text))
        scale = f"{middle - span / 2.0:.2f} … {middle + span / 2.0:.2f}"
        painter.drawText(self.width() - 6 - self.fontMetrics().horizontalAdvance(scale), line, scale)

        for index, color in ((1, before_color), (2, AFTER_COLOR)):
            painter.setPen(QPen(color, 1.5))
            painter.drawPolyline(QPolygonF([to_screen(values[0], values[index]) for values in self.__values]))
