import numpy
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter, QPalette, QPen, QPolygonF
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from foxyface.ui.widgets.SignalPlot import AFTER_COLOR

_MARGIN: float = 8.0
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
        self.__live: tuple[float, float] | None = None
        self.set_points([])

        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setToolTip("Drag a point to move it.\nDouble click: add a point.\nRight click: remove a point.")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def sizeHint(self, /):
        return QSize(200, 200)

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

    def __get_line(self) -> list[list[float]]:
        return [[self.__minimum, self.__minimum], [self.__maximum, self.__maximum]]

    # ==== Mouse ====

    def mousePressEvent(self, event, /):
        index = self.__find(event.position())
        if event.button() == Qt.MouseButton.LeftButton:
            self.__dragged = index
        elif event.button() == Qt.MouseButton.RightButton and index not in (None, 0, len(self.__points) - 1):
            del self.__points[index]
            self.__dragged = None
            self.update()
            self.changed.emit()

    def mouseMoveEvent(self, event, /):
        if self.__dragged is None:
            return
        self.__move(self.__dragged, *self.__from_screen(event.position()))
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
        self.__points.insert(index, [x, y])
        self.__move(index, x, y)
        self.__dragged = index
        self.update()
        self.changed.emit()

    def __find(self, position: QPointF) -> int | None:
        distances = [(self.__to_screen(*point) - position).manhattanLength() for point in self.__points]
        index = distances.index(min(distances))
        return index if distances[index] <= 3 * _RADIUS else None

    def __move(self, index: int, x: float, y: float):
        """The library takes only inputs that grow and outputs that go only up or only down."""
        points = self.__points
        last = len(points) - 1
        if index in (0, last):
            x = points[index][0]
        else:
            x = min(max(x, points[index - 1][0] + _STEP), points[index + 1][0] - _STEP)

        outputs = [point[1] for i, point in enumerate(points) if i != index]
        is_up = outputs[0] <= outputs[-1]
        low = self.__minimum if is_up else self.__maximum  # The output at the beginning of the line
        high = self.__maximum if is_up else self.__minimum
        if len(outputs) > 1:  # With two points the direction is free
            low = points[index - 1][1] if index > 0 else low
            high = points[index + 1][1] if index < last else high
        y = min(max(y, min(low, high)), max(low, high))
        points[index] = [round(x, 3), round(y, 3)]

    # ==== Painting ====

    def __area(self) -> QRectF:
        return QRectF(self.rect()).adjusted(_MARGIN, _MARGIN, -_MARGIN, -_MARGIN)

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
        grid = palette.color(QPalette.ColorRole.Text)
        grid.setAlphaF(0.15)
        painter.setPen(QPen(grid, 1))
        for value in numpy.linspace(self.__minimum, self.__maximum, 5):
            painter.drawLine(self.__to_screen(value, self.__minimum), self.__to_screen(value, self.__maximum))
            painter.drawLine(self.__to_screen(self.__minimum, value), self.__to_screen(self.__maximum, value))
        painter.setPen(QPen(grid, 1, Qt.PenStyle.DashLine))
        painter.drawLine(area.bottomLeft(), area.topRight())

        points = [self.__to_screen(*point) for point in self.__points]
        painter.setPen(QPen(AFTER_COLOR, 2))
        painter.drawPolyline(QPolygonF(points))
        painter.setBrush(palette.brush(QPalette.ColorRole.Base))
        for point in points:
            painter.drawEllipse(point, _RADIUS, _RADIUS)

        if self.__live is not None:
            text = palette.color(QPalette.ColorRole.Text)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(text)
            painter.drawEllipse(self.__to_screen(*self.__live), 4.0, 4.0)
