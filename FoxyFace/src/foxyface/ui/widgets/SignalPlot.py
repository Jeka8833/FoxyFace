import math
from collections import deque

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen, QPolygonF
from PySide6.QtWidgets import QSizePolicy, QWidget

# The colors of the palette depend on Windows and are not always visible on this background
OUTPUT_COLOR: QColor = QColor("#3b8eea")

_SECONDS: int = 5
_MINIMUM_SPAN: float = 0.05  # So small trembling looks small when nothing else moves
_STEPS: tuple[float, ...] = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0)
_MAXIMUM_STEPS: int = 6
_KEY: int = 14


def get_ink(palette: QPalette, strength: float) -> QColor:
    text, base = palette.color(QPalette.ColorRole.Text), palette.color(QPalette.ColorRole.Base)
    return QColor.fromRgbF(*(strength * a + (1.0 - strength) * b
                             for a, b in zip(text.getRgbF()[:3], base.getRgbF()[:3])))


class SignalPlot(QWidget):
    """The last seconds of a value: the input and the output of its filter and curve."""

    def __init__(self, minimum: float, maximum: float):
        super().__init__()

        self.__minimum = minimum
        self.__maximum = maximum
        self.__values: deque[tuple[float, float, float]] = deque(maxlen=2000)  # Time, input, output
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def sizeHint(self, /):
        return QSize(320, 160)

    def minimumSizeHint(self, /):
        return QSize(320, 120)

    def add(self, moment: float, input_value: float, output_value: float):
        self.__values.append((moment, input_value, output_value))
        while len(self.__values) > 2 and self.__values[1][0] < moment - _SECONDS:
            self.__values.popleft()
        self.update()

    def paintEvent(self, event, /):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        painter.fillRect(self.rect(), palette.brush(QPalette.ColorRole.Base))

        metrics = self.fontMetrics()
        line = metrics.height()
        numbers_width = metrics.horizontalAdvance("-0.00" if self.__minimum < 0.0 else "0.00")
        area = QRectF(self.rect()).adjusted(line + numbers_width + 14, line + 14,
                                            -metrics.horizontalAdvance("Now") / 2 - 6, -line - 8)

        text_color = get_ink(palette, 0.75)
        input_color = get_ink(palette, 0.5)
        self.__paint_legend(painter, area.left(), (("Input (after calibration)", input_color),
                                                   ("Output (what programs get)", OUTPUT_COLOR)))

        bottom, top, step = self.__get_scale(min(_MAXIMUM_STEPS, max(2, int(area.height() / (1.5 * line)))))

        def to_y(value: float) -> float:
            return area.bottom() - (value - bottom) / (top - bottom) * area.height()

        grid_pen = QPen(get_ink(palette, 0.15), 1)
        for i in range(round((top - bottom) / step) + 1):
            y = to_y(bottom + i * step)
            painter.setPen(grid_pen)
            painter.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            painter.setPen(text_color)
            painter.drawText(QRectF(area.left() - numbers_width - 8, y - line / 2, numbers_width + 2, line),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             f"{bottom + i * step + 0.0:.2f}")
        for second in range(_SECONDS + 1):
            x = area.right() - second / _SECONDS * area.width()
            painter.setPen(grid_pen)
            painter.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
            painter.setPen(text_color)
            painter.drawText(QRectF(x - 40, area.bottom() + 4, 80, line), Qt.AlignmentFlag.AlignCenter,
                             "Now" if second == 0 else f"{second} s ago" if second == _SECONDS else f"{second} s")
        paint_vertical_text(painter, QRectF(4, area.top(), line, area.height()), "Value")

        if len(self.__values) < 2:
            painter.drawText(area, Qt.AlignmentFlag.AlignCenter, "No data")
            return

        painter.setClipRect(area.adjusted(0, -2, 0, 2))
        now = self.__values[-1][0]
        for index, color in ((1, input_color), (2, OUTPUT_COLOR)):
            points = QPolygonF([QPointF(area.right() - (now - values[0]) / _SECONDS * area.width(),
                                        to_y(values[index])) for values in self.__values])
            pen = QPen(color, 1)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.drawPolyline(points)
            painter.drawPolyline(points.translated(0.0, 0.7))

    def __paint_legend(self, painter: QPainter, x: float, entries: tuple[tuple[str, QColor], ...]):
        metrics = self.fontMetrics()
        for name, color in entries:
            painter.setPen(QPen(color, 2))
            painter.drawLine(QPointF(x, 6 + metrics.height() / 2), QPointF(x + _KEY, 6 + metrics.height() / 2))
            painter.setPen(get_ink(self.palette(), 1.0))
            painter.drawText(QPointF(x + _KEY + 6, 6 + metrics.ascent()), name)
            x += _KEY + 6 + metrics.horizontalAdvance(name) + 20

    def __get_scale(self, maximum_steps: int) -> tuple[float, float, float]:
        if len(self.__values) < 2:
            low, high = self.__minimum, self.__maximum
        else:
            low = min(min(values[1:]) for values in self.__values)
            high = max(max(values[1:]) for values in self.__values)
        if high - low < _MINIMUM_SPAN:
            low = min(max((low + high - _MINIMUM_SPAN) / 2.0, self.__minimum), self.__maximum - _MINIMUM_SPAN, low)
            high = max(low + _MINIMUM_SPAN, high)

        for step in _STEPS:
            first, last = math.floor(low / step + 0.001), math.ceil(high / step - 0.001)
            if last - first <= maximum_steps:
                break
        return first * step, last * step, step


def paint_vertical_text(painter: QPainter, area: QRectF, text: str):
    painter.save()
    painter.translate(area.center())
    painter.rotate(-90.0)
    painter.drawText(QRectF(-area.height() / 2.0, -area.width() / 2.0, area.height(), area.width()),
                     Qt.AlignmentFlag.AlignCenter, text)
    painter.restore()
