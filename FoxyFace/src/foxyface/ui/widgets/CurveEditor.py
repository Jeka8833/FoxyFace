from itertools import pairwise

import numpy
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter, QPalette, QPen, QPolygonF
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from foxyface.ui.widgets.SignalPlot import OUTPUT_COLOR, get_ink, paint_vertical_text

_SIZE: int = 190
_MARGIN: int = 8
_RADIUS: float = 5.0
_STEP: float = 0.01  # The inputs must grow


class CurveEditor(QWidget):
    """A line through points that can be moved with the mouse: input from left to right, output from bottom to top."""
    changed = Signal()

    def __init__(self, minimum: float, maximum: float):
        super().__init__()

        self.__minimum = minimum
        self.__maximum = maximum
        self.__points: list[list[float]] = []
        self.__dragged: int | None = None
        self.__drag_start: list[list[float]] = []
        self.__live: tuple[float, float] | None = None
        self.__numbers = (minimum, (minimum + maximum) / 2.0, maximum)
        metrics = self.fontMetrics()
        self.__left = metrics.height() + max(metrics.horizontalAdvance(f"{value:g}") for value in self.__numbers) + 14
        self.__bottom = 2 * metrics.height() + 8
        self.set_points([])

        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def sizeHint(self, /):
        return QSize(self.__left + _SIZE + _MARGIN, _MARGIN + _SIZE + self.__bottom)

    def get_points(self) -> list[list[float]]:
        """Empty: a straight line, the value does not change."""
        return [] if self.__points == self.__get_line() else [point.copy() for point in self.__points]

    def set_points(self, points: list[list[float]]):
        self.__points = [point.copy() for point in points] or self.__get_line()
        self.__dragged = None
        self.update()

    def set_live(self, live: tuple[float, float] | None):
        """The input and the output at this moment."""
        if self.__live != live:
            self.__live = live
            self.update()

    def __get_live_point(self, x: float, y: float) -> tuple[float, float]:
        places = []
        for (x1, y1), (x2, y2) in pairwise(self.__points):
            if y1 == y2:
                places.append((min(max(x, x1), x2), y1))
            else:
                part = min(max((y - y1) / (y2 - y1), 0.0), 1.0)
                places.append((x1 + part * (x2 - x1), y1 + part * (y2 - y1)))
        return min(places, key=lambda place: (round(abs(place[1] - y), 3), abs(place[0] - x)))

    def __get_line(self) -> list[list[float]]:
        return [[self.__minimum, self.__minimum], [self.__maximum, self.__maximum]]

    # ==== Mouse ====

    def mousePressEvent(self, event, /):
        index = self.__find(event.position())
        if event.button() == Qt.MouseButton.LeftButton:
            self.__start_drag(index)
        elif event.button() == Qt.MouseButton.RightButton and index not in (None, 0, len(self.__points) - 1):
            del self.__points[index]
            self.__dragged = None
            self.update()
            self.changed.emit()

    def mouseMoveEvent(self, event, /):
        if self.__dragged is None:
            return
        self.__drag_to(*self.__from_screen(event.position()))
        x, y = self.__points[self.__dragged]
        QToolTip.showText(event.globalPosition().toPoint(), f"{x:.2f} → {y:.2f}", self)
        self.update()
        self.changed.emit()

    def mouseReleaseEvent(self, event, /):
        self.__dragged = None

    def mouseDoubleClickEvent(self, event, /):
        if event.button() != Qt.MouseButton.LeftButton or self.__find(event.position()) is not None:
            return
        x, y = self.__from_screen(event.position())
        index = next((i for i, point in enumerate(self.__points) if point[0] > x), 0)
        if index == 0 or self.__points[index][0] - self.__points[index - 1][0] < 2 * _STEP:
            return  # No place for one more point
        x1, y1 = self.__points[index - 1]
        x2, y2 = self.__points[index]
        self.__points.insert(index, [round(min(max(x, x1 + _STEP), x2 - _STEP), 3),
                                     round(min(max(y, min(y1, y2)), max(y1, y2)), 3)])
        self.__start_drag(index)
        self.update()
        self.changed.emit()

    def __find(self, position: QPointF) -> int | None:
        distances = [(self.__to_screen(*point) - position).manhattanLength() for point in self.__points]
        index = distances.index(min(distances))
        return index if distances[index] <= 3 * _RADIUS else None

    def __start_drag(self, index: int | None):
        self.__dragged = index
        self.__drag_start = [point.copy() for point in self.__points]

    def __drag_to(self, x: float, y: float):
        """The library takes only inputs that grow and outputs that go only up or only down."""
        inputs = [point[0] for point in self.__drag_start]
        outputs = [point[1] for point in self.__drag_start]
        index = self.__dragged
        if index in (0, len(inputs) - 1):
            outputs = self.__move_end(inputs, outputs, index, y)
        else:
            inputs[index] = min(max(x, inputs[index - 1] + _STEP), inputs[index + 1] - _STEP)
            outputs = self.__move_middle(outputs, index, y)
        self.__points = [[round(x, 3), round(y, 3)] for x, y in zip(inputs, outputs)]

    @staticmethod
    def __move_end(inputs: list[float], outputs: list[float], index: int, y: float) -> list[float]:
        source = outputs if outputs[0] != outputs[-1] else inputs
        parts = [(value - source[0]) / (source[-1] - source[0]) for value in source]
        first, last = (y, outputs[-1]) if index == 0 else (outputs[0], y)
        return [first + part * (last - first) for part in parts]

    @staticmethod
    def __move_middle(outputs: list[float], index: int, y: float) -> list[float]:
        if outputs[0] != outputs[-1]:
            is_up = outputs[0] < outputs[-1]
        else:
            is_up = (y > outputs[0]) == (2 * index >= len(outputs) - 1)
        lower, upper = (min, max) if is_up else (max, min)
        return [*(lower(value, y) for value in outputs[:index]), y, *(upper(value, y) for value in outputs[index + 1:])]

    # ==== Painting ====

    def __area(self) -> QRectF:
        return QRectF(self.rect()).adjusted(self.__left, _MARGIN, -_MARGIN, -self.__bottom)

    def __to_screen(self, x: float, y: float) -> QPointF:
        area = self.__area()
        size = self.__maximum - self.__minimum
        return QPointF(area.left() + (x - self.__minimum) / size * area.width(),
                       area.bottom() - (y - self.__minimum) / size * area.height())

    def __from_screen(self, position: QPointF) -> tuple[float, float]:
        area = self.__area()
        size = self.__maximum - self.__minimum
        x = self.__minimum + (position.x() - area.left()) / area.width() * size
        y = self.__minimum + (area.bottom() - position.y()) / area.height() * size
        return min(max(x, self.__minimum), self.__maximum), min(max(y, self.__minimum), self.__maximum)

    def paintEvent(self, event, /):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        area = self.__area()

        painter.fillRect(self.rect(), palette.brush(QPalette.ColorRole.Base))
        painter.setPen(QPen(get_ink(palette, 0.15), 1))
        for value in numpy.linspace(self.__minimum, self.__maximum, 5):
            painter.drawLine(self.__to_screen(value, self.__minimum), self.__to_screen(value, self.__maximum))
            painter.drawLine(self.__to_screen(self.__minimum, value), self.__to_screen(self.__maximum, value))
        self.__paint_axes(painter, area)

        points = [self.__to_screen(*point) for point in self.__points]
        painter.setPen(QPen(OUTPUT_COLOR, 2))
        painter.drawPolyline(QPolygonF(points))
        painter.setBrush(palette.brush(QPalette.ColorRole.Base))
        for point in points:
            painter.drawEllipse(point, _RADIUS, _RADIUS)

        if self.__live is not None:
            text = palette.color(QPalette.ColorRole.Text)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(text)
            painter.drawEllipse(self.__to_screen(*self.__get_live_point(*self.__live)), 4.0, 4.0)

    def __paint_axes(self, painter: QPainter, area: QRectF):
        line = self.fontMetrics().height()
        painter.setPen(get_ink(self.palette(), 0.75))
        for value in self.__numbers:
            x, y = self.__to_screen(value, value).toTuple()
            painter.drawText(QRectF(0, y - line / 2, area.left() - 8, line),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{value:g}")
            painter.drawText(QRectF(x - 20, area.bottom() + 6, 40, line),
                             Qt.AlignmentFlag.AlignCenter, f"{value:g}")

        painter.setPen(get_ink(self.palette(), 1.0))
        painter.drawText(QRectF(area.left(), area.bottom() + 6 + line, area.width(), line),
                         Qt.AlignmentFlag.AlignCenter, "Input")
        paint_vertical_text(painter, QRectF(2, area.top(), line, area.height()), "Output")
