"""Histograma de intensidades con inspección de cada intervalo."""

from math import log1p

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QWidget


_CHANNELS = (("R", "#ff7077"), ("G", "#53dd90"), ("B", "#629aff"))
_GRAY = ("Gris", "#e4ebf5")


class HistogramView(QWidget):
    levelChanged = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(125)
        self.setMinimumWidth(288)
        self.setMouseTracking(True)
        self.setAccessibleName("Histograma de intensidad")
        self._log = False
        self.clear()

    def set_logarithmic(self, active):
        self._log = active
        self.update()

    def clear(self):
        self._series = ()
        self._level = None
        self.setAccessibleDescription("En espera del histograma")
        self.update()

    def set_counts(self, counts: tuple[tuple[int, ...], ...], channel: str):
        """Usa una escala común para los canales visibles."""
        if len(counts) == 1:
            visible = ((_GRAY, counts[0]),)
        elif channel == "all":
            visible = tuple(zip(_CHANNELS, counts, strict=True))
        else:
            index = {"r": 0, "g": 1, "b": 2}[channel]
            visible = ((_CHANNELS[index], counts[index]),)

        self._series = tuple(
            (name, QColor(color), bins, sum(bins))
            for (name, color), bins in visible
        )
        self._peak = max(1, max(max(bins) for _, bins in visible))
        self.inspect(None)

    def inspect(self, level):
        self._level = level
        self._title = "Total" if level is None else f"Nivel {level}"
        self._labels = [
            (f"{name} {total if level is None else bins[level]}", color)
            for name, color, bins, total in self._series
        ]
        self.setAccessibleDescription(
            " · ".join([self._title] + [text for text, _ in self._labels])
        )
        self.update()

    def _plot(self):
        return self.rect().adjusted(16, 28, -16, -23)

    def mouseMoveEvent(self, event):
        if self._series:
            plot = self._plot()
            point = event.position().toPoint()
            level = None
            if plot.contains(point):
                level = (point.x() - plot.left()) * 256 // plot.width()
            if level != self._level:
                self.inspect(level)
                self.levelChanged.emit(level)

    def leaveEvent(self, event):
        if self._level is not None:
            self.inspect(None)
            self.levelChanged.emit(None)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#111922"))
        painter.setPen(QColor("#aebdd1"))
        center = Qt.AlignmentFlag.AlignCenter
        if not self._series:
            painter.drawText(self.rect(), center, self.accessibleDescription())
            return

        plot = self._plot()
        font = painter.font()
        font.setPixelSize(11 if self.width() < 400 else 12)
        painter.setFont(font)
        painter.drawText(8, 0, 64, 27, center, self._title)
        width = (self.width() - 80) // len(self._labels)
        for i, (label, color) in enumerate(self._labels):
            painter.setPen(color)
            painter.drawText(72 + i * width, 0, width, 27, center, label)

        # El techo entero invierte la división usada al localizar el cursor.
        def edge(level):
            return plot.left() + (level * plot.width() + 255) // 256

        painter.setPen(QColor("#aebdd1"))
        for level in (0, 64, 128, 192, 255):
            x = edge(level)
            painter.fillRect(x, plot.top(), 1, plot.height(), QColor("#273442"))
            painter.drawText(x - 15, plot.bottom() + 1, 30, 22, center, str(level))
        painter.drawLine(plot.bottomLeft(), plot.bottomRight())
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        peak = log1p(self._peak) if self._log else self._peak
        for _, color, bins, _ in self._series:
            for level, count in enumerate(bins):
                if count:
                    amplitude = log1p(count) if self._log else count
                    height = max(1, round(amplitude * (plot.height() - 1) / peak))
                    x = edge(level)
                    painter.fillRect(x, plot.bottom() - height, edge(level + 1) - x,
                                     height, color)
        if self._level is not None:
            painter.setPen(Qt.GlobalColor.white)
            x = edge(self._level)
            painter.drawLine(x, plot.top(), x, plot.bottom())
