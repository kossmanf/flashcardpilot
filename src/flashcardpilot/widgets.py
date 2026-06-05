# Copyright (c) 2026 Fabian Kossmann.
# Source code authored by Fabian Kossmann and released under the MIT License.

from PyQt6.QtWidgets import QWidget, QSizePolicy
from PyQt6.QtCore import Qt, QPoint, QSize
from PyQt6.QtGui import QPixmap, QPainter, QPen, QColor


class DrawingArea(QWidget):
    """Interactive canvas used for handwritten card annotations."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(700, 800)

        self.image = QPixmap(700, 800)
        self.image.fill(Qt.GlobalColor.white)

        self.last_point = None
        self.pen_color = QColor("black")
        self.pen_width = 3
        self.eraser_width = 25
        self.tool = "pen"
        self.resize_handle_size = 18
        self.is_resizing_canvas = False
        self.resize_start_point = QPoint()
        self.resize_start_size = QSize()
        self.minimum_canvas_width = 300
        self.minimum_canvas_height = 300
        self.setMouseTracking(True)

    def set_pen(self):
        self.tool = "pen"

    def set_eraser(self):
        self.tool = "eraser"

    def set_color(self, color):
        self.pen_color = QColor(color)
        self.tool = "pen"

    def clear(self):
        self.image.fill(Qt.GlobalColor.white)
        self.update()

    def resize_canvas(self, width, height):
        """Resize the visible canvas while keeping existing ink pixels intact."""
        width = max(self.minimum_canvas_width, int(width))
        height = max(self.minimum_canvas_height, int(height))
        parent = self.parentWidget()
        if parent is not None and parent.width() > 0 and parent.height() > 0:
            width = min(width, parent.width())
            height = min(height, parent.height())

        image_width = max(width, self.image.width())
        image_height = max(height, self.image.height())

        if image_width != self.image.width() or image_height != self.image.height():
            new_image = QPixmap(image_width, image_height)
            new_image.fill(Qt.GlobalColor.white)

            painter = QPainter(new_image)
            painter.drawPixmap(0, 0, self.image)
            painter.end()

            self.image = new_image
        self.setFixedSize(width, height)
        self.update()

    def set_image(self, pixmap: QPixmap):
        """Replace the current drawing with a stored annotation image."""
        if pixmap.size() != self.image.size():
            self.resize_canvas(pixmap.width(), pixmap.height())

        new_image = QPixmap(self.image.size())
        new_image.fill(Qt.GlobalColor.white)

        painter = QPainter(new_image)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()

        self.image = new_image
        self.update()

    def set_pen_width(self, value):
        self.pen_width = value

    def set_eraser_width(self, value):
        self.eraser_width = value

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.is_in_resize_handle(event.position().toPoint()):
                # Dragging the lower-right handle resizes the drawing surface.
                self.is_resizing_canvas = True
                self.resize_start_point = event.globalPosition().toPoint()
                self.resize_start_size = self.image.size()
                return

            self.last_point = event.position().toPoint()

    def mouseMoveEvent(self, event):
        current_point = event.position().toPoint()

        if self.is_resizing_canvas:
            delta = event.globalPosition().toPoint() - self.resize_start_point
            self.resize_canvas(
                self.resize_start_size.width() + delta.x(),
                self.resize_start_size.height() + delta.y(),
            )
            return

        if self.is_in_resize_handle(current_point):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        else:
            self.unsetCursor()

        if event.buttons() & Qt.MouseButton.LeftButton:
            if self.last_point is None:
                return

            painter = QPainter(self.image)

            if self.tool == "pen":
                pen = QPen(self.pen_color, self.pen_width)
            else:
                # The eraser is implemented by drawing white strokes.
                pen = QPen(QColor("white"), self.eraser_width)

            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

            painter.setPen(pen)
            painter.drawLine(self.last_point, current_point)
            painter.end()

            self.last_point = current_point
            self.update()

    def mouseReleaseEvent(self, event):
        self.is_resizing_canvas = False
        self.last_point = None

    def is_in_resize_handle(self, point):
        return (
            point.x() >= self.width() - self.resize_handle_size
            and point.y() >= self.height() - self.resize_handle_size
        )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.image)
        painter.setPen(QPen(QColor("#888888"), 1))
        for offset in (4, 8, 12):
            painter.drawLine(
                self.width() - offset,
                self.height() - 2,
                self.width() - 2,
                self.height() - offset,
            )


class CanvasFrame(QWidget):
    """Container that prevents the drawing area from outgrowing its panel."""

    def __init__(self, drawing_area):
        super().__init__()
        self.drawing_area = drawing_area
        self.drawing_area.setParent(self)
        self.setMinimumSize(
            self.drawing_area.minimum_canvas_width,
            self.drawing_area.minimum_canvas_height,
        )
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if (
            self.drawing_area.width() > self.width()
            or self.drawing_area.height() > self.height()
        ):
            self.drawing_area.resize_canvas(
                min(self.drawing_area.width(), self.width()),
                min(self.drawing_area.height(), self.height()),
            )

