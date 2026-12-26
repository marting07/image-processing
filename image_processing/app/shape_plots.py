"""Gráficas de las prácticas de reconocimiento."""

from math import ceil

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from image_processing.lab.segmentation import PALETTE
from image_processing.lab.shape_recognition import KINDS


SHORT = tuple(f"{name[:4]}." for name in KINDS)
TEXT, LINE, WRONG = "#c8d3e2", "#435368", "#ff5d73"


class MeasurePlot(QWidget):
    """Muestras de entrenamiento, figuras de prueba y centros en dos medidas."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Medidas de las figuras")
        self.names, self.dots, self.rings, self.centers, self.active = ("", ""), (), (), (), None

    def show_samples(self, names, dots, rings, centers):
        """Cada elemento es (u, v, clase). La clase None se dibuja en gris."""
        self.names, self.dots, self.rings, self.centers = names, dots, rings, centers
        self.update()

    def mark(self, active):
        self.active = active
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect()).adjusted(30, 10, -10, -24)
        painter.fillRect(area, QColor("#101722"))
        points = (*self.dots, *self.rings, *self.centers)
        if not points:
            return
        limits = []
        for axis in (0, 1):
            low, high = min(p[axis] for p in points), max(p[axis] for p in points)
            pad = .06 * (high - low) or .5
            limits.append((low - pad, high + pad))

        def place(u, v):
            (a, b), (c, d) = limits
            return QPointF(area.left() + (u - a) / (b - a) * area.width(),
                           area.bottom() - (v - c) / (d - c) * area.height())

        def color(kind):
            return QColor(*PALETTE[kind]) if kind is not None else QColor("#98a5b8")

        painter.setPen(QColor(TEXT))
        base = QRectF(area.left(), area.bottom() + 2, area.width(), 20)
        for value, side in ((limits[0][0], Qt.AlignmentFlag.AlignLeft),
                            (limits[0][1], Qt.AlignmentFlag.AlignRight)):
            painter.drawText(base, side, f"{value:.2f}")
        painter.drawText(base, Qt.AlignmentFlag.AlignHCenter, self.names[0])
        painter.save()
        painter.rotate(-90)
        painter.drawText(QRectF(-area.bottom(), 4, area.height(), 20),
                         Qt.AlignmentFlag.AlignHCenter, self.names[1])
        painter.restore()
        for u, v, kind in self.dots:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color(kind))
            painter.drawEllipse(place(u, v), 2, 2)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for u, v, kind in self.rings:
            painter.setPen(QPen(color(kind), 1.4))
            painter.drawEllipse(place(u, v), 5, 5)
        for u, v, kind in self.centers:
            middle = place(u, v)
            for shade, width in ((QColor("#101722"), 5), (color(kind), 2.4)):
                painter.setPen(QPen(shade, width))
                painter.drawLine(middle - QPointF(6, 0), middle + QPointF(6, 0))
                painter.drawLine(middle - QPointF(0, 6), middle + QPointF(0, 6))
        if self.active is not None:
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.drawEllipse(place(*self.active), 9, 9)


class ConfusionView(QWidget):
    """Filas verdaderas y columnas asignadas. Los aciertos quedan en la diagonal."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Matriz de confusión")
        self.table = self.rows = self.titles = ()
        self.classes = 0

    def show_table(self, table, rows, titles, classes):
        """Las primeras classes filas tienen columna propia. Las demás aciertan en la última."""
        self.table, self.rows, self.titles, self.classes = table, rows, titles, classes
        self.update()

    def paintEvent(self, event):
        if not self.table:
            return
        painter = QPainter(self)
        titles, classes = self.titles, self.classes
        left = 84 if max(map(len, self.rows)) > 2 else 24
        top = 22
        width = (self.width() - left - 4) / len(titles)
        height = (self.height() - top - 4) / len(self.rows)
        center = Qt.AlignmentFlag.AlignCenter
        for j, title in enumerate(titles):
            painter.setPen(QColor(*PALETTE[j]) if j < classes else QColor(TEXT))
            painter.drawText(QRectF(left + j * width, 0, width, top), center, title)
        for i, row in enumerate(self.table):
            painter.setPen(QColor(*PALETTE[i]) if i < classes else QColor(TEXT))
            painter.drawText(QRectF(0, top + i * height, left - 6, height),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, self.rows[i])
            for j, count in enumerate(row):
                cell = QRectF(left + j * width, top + i * height, width - 2, height - 2)
                shade = QColor("#2f8f7f" if min(i, classes) == j else WRONG)
                shade.setAlphaF(count / sum(row))
                painter.fillRect(cell, QColor("#101722"))
                painter.fillRect(cell, shade)
                painter.setPen(QColor("#ffffff" if count else LINE))
                painter.drawText(cell, center, str(count))


class LearningPlot(QWidget):
    """Fracción de errores de cada época en entrenamiento y en validación."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Errores por época")
        self.curves, self.best = (), 0

    def show_curves(self, curves, best):
        """curves contiene (color, fracciones). best es la época conservada, desde 1, o 0."""
        self.curves, self.best = curves, best
        self.update()

    def paintEvent(self, event):
        if not self.curves:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect()).adjusted(44, 10, -10, -24)
        painter.fillRect(area, QColor("#101722"))
        last = max(len(values) for _, values in self.curves)
        # Cortar la escala en una decena entera deja ver los errores pequeños.
        top = max(1, ceil(10 * max(max(values) for _, values in self.curves))) / 10

        def place(epoch, share):
            return QPointF(area.left() + (epoch - 1) / max(1, last - 1) * area.width(),
                           area.bottom() - share / top * area.height())

        for share in (0, top / 2, top):
            painter.setPen(QColor(LINE))
            painter.drawLine(place(1, share), QPointF(area.right(), place(1, share).y()))
            painter.setPen(QColor(TEXT))
            y = place(1, share).y()
            painter.drawText(QRectF(0, y - 10, area.left() - 4, 20), Qt.AlignmentFlag.AlignVCenter
                             | Qt.AlignmentFlag.AlignRight, f"{100 * share:.0f} %")
        base = QRectF(area.left(), area.bottom() + 2, area.width(), 20)
        painter.drawText(base, Qt.AlignmentFlag.AlignLeft, "1")
        painter.drawText(base, Qt.AlignmentFlag.AlignHCenter, "Época")
        painter.drawText(base, Qt.AlignmentFlag.AlignRight, str(last))
        for color, values in self.curves:
            painter.setPen(QPen(QColor(color), 2))
            painter.drawPolyline([place(k, value) for k, value in enumerate(values, 1)])
        if self.best:
            painter.setPen(QPen(QColor("#ffffff"), 1.4, Qt.PenStyle.DashLine))
            painter.drawLine(place(self.best, 0), place(self.best, top))


class ErrorCurves(QWidget):
    """Conocidas rechazadas y desconocidas aceptadas según el umbral."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Errores según el umbral")
        self.curves, self.limit = (), 0.0

    def show_curves(self, curves, limit):
        """curves contiene (color, pares de umbral y fracción)."""
        self.curves, self.limit = curves, limit
        self.update()

    def paintEvent(self, event):
        if not self.curves:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect()).adjusted(44, 10, -10, -24)
        painter.fillRect(area, QColor("#101722"))
        end = self.curves[0][1][-1][0]

        def place(value, share):
            return QPointF(area.left() + value / end * area.width(),
                           area.bottom() - share * area.height())

        for share in (0, .5, 1):
            painter.setPen(QColor(LINE))
            painter.drawLine(place(0, share), place(end, share))
            painter.setPen(QColor(TEXT))
            y = place(0, share).y()
            painter.drawText(QRectF(0, y - 10, area.left() - 4, 20), Qt.AlignmentFlag.AlignVCenter
                             | Qt.AlignmentFlag.AlignRight, f"{100 * share:.0f} %")
        base = QRectF(area.left(), area.bottom() + 2, area.width(), 20)
        painter.drawText(base, Qt.AlignmentFlag.AlignLeft, "0")
        painter.drawText(base, Qt.AlignmentFlag.AlignHCenter, "Umbral de distancia")
        painter.drawText(base, Qt.AlignmentFlag.AlignRight, f"{end:.2g}")
        for color, points in self.curves:
            painter.setPen(QPen(QColor(color), 2))
            painter.drawPolyline([place(*point) for point in points])
        painter.setPen(QPen(QColor("#ffffff"), 1.4, Qt.PenStyle.DashLine))
        painter.drawLine(place(min(self.limit, end), 0), place(min(self.limit, end), 1))
