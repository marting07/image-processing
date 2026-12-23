"""Gráfica de señales 1D con inspección de muestras sobre un eje común."""

from bisect import bisect_left
from math import ceil, floor, log10

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QWidget


COLORS = ("#65e3cc", "#ffc36a", "#c4a0ff", "#73adff")
_BACKGROUND = "#111922"


def legend_text(graph, index):
    values = []
    for name, trace, color in zip(graph.names, graph.series, COLORS):
        value = "—" if index is None else f"{trace[index]:.6g}"
        values.append(f'<span style="color:{color}">● {name} &nbsp;<b>{value}</b></span>')
    return " &nbsp; ".join(values)


def sample_table(names, rows, active=None):
    lines = ["<tr>" + "".join(f"<th>{name}</th>" for name in names) + "</tr>"]
    for row in rows:
        bg = ' bgcolor="#23504e"' if row[0] == active else ""
        cells = "".join(f'<td align="center">{v}</td>' for v in row)
        lines.append(f"<tr{bg}>{cells}</tr>")
    return '<table width="100%" cellpadding="3" cellspacing="2">' + "".join(lines) + "</table>"


def neighborhood_text(graph, index):
    start = max(0, min(index - 2, len(graph.axis) - 5))
    rows = [(graph.axis[i], *(f"{s[i]:.5g}" for s in graph.series))
            for i in range(start, min(start + 5, len(graph.axis)))]
    return sample_table(("n", *graph.names), rows, graph.axis[index])


def _ticks(low, high, divisions):
    """Graduaciones en múltiplos de 1, 2 o 5 por potencia de diez."""
    target = (high - low) / divisions
    if not target:
        yield 0.0
        return
    unit = 10.0 ** floor(log10(target)) or target
    step = next(k * unit for k in (1, 2, 5, 10, 20) if k * unit >= target)
    for i in range(ceil(low / step - 1e-10), floor(high / step + 1e-10) + 1):
        yield i * step


class SignalPlot(QWidget):
    sampleSelected = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(380, 155)
        self.setAccessibleName("Gráfica de señales")
        self.setCursor(Qt.CursorShape.CrossCursor)
        self._xs = ()
        self._marks = ()
        self._selected = None
        self._omitted = frozenset()

    def set_series(self, xs, traces, xlabel, *, stems=False, selected=None, extent=0, omitted=()):
        """Recibe abscisas crecientes y de una a cuatro trazas de igual longitud."""
        if not xs or not 1 <= len(traces) <= len(COLORS) or any(
            len(trace) != len(xs) for trace in traces
        ):
            raise ValueError("Se necesitan de una a cuatro trazas completas.")
        self._marks = ()
        self._xs = xs
        self._traces = traces
        self._xlabel = xlabel
        self._stems = stems
        self._omitted = frozenset(omitted)
        self._low = min(-extent, *(min(trace) for trace in traces))
        self._high = max(extent, *(max(trace) for trace in traces))
        if self._low == self._high:
            self._low, self._high = -1, 1
        self.set_selected(selected)

    def set_selected(self, index):
        """Sincroniza la selección externa sin volver a emitir la señal."""
        if index is not None and not 0 <= index < len(self._xs):
            raise IndexError("Muestra fuera de la gráfica.")
        self._selected = index
        description = f"{self._xlabel} · {len(self._xs)} muestras" if self._xs else ""
        if index is not None and index in self._omitted:
            description += f" · {self._xs[index]:g} → indefinida"
        elif index is not None:
            values = ", ".join(f"{trace[index]:g}" for trace in self._traces)
            description += f" · {self._xs[index]:g} → {values}"
        self.setAccessibleDescription(description)
        self.update()

    def mark_samples(self, positions):
        """Resalta muestras que intervienen en la suma seleccionada."""
        self._marks = tuple(positions)
        self.update()

    def _plot(self):
        return QRectF(self.rect()).adjusted(70, 14, -42, -44)

    def _select_at(self, px):
        if not self._xs:
            return
        plot = self._plot()
        fraction = (px - plot.left()) / plot.width()
        x = self._xs[0] + fraction * (self._xs[-1] - self._xs[0])
        index = bisect_left(self._xs, x)
        if index == len(self._xs) or (
            index and x - self._xs[index - 1] <= self._xs[index] - x
        ):
            index -= 1
        self.set_selected(index)
        self.sampleSelected.emit(index)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._select_at(event.position().x())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._select_at(event.position().x())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(_BACKGROUND))
        if not self._xs:
            return

        plot = self._plot()
        first, last = self._xs[0], self._xs[-1]

        def px(x):
            if first == last:
                return plot.center().x()
            return plot.left() + (x - first) / (last - first) * plot.width()

        def py(y):
            return plot.bottom() - (y - self._low) / (self._high - self._low) * plot.height()

        font = painter.font()
        font.setPixelSize(11 if self.width() < 480 else 12)
        painter.setFont(font)
        center = Qt.AlignmentFlag.AlignCenter
        muted = QColor("#aebdd1")
        grid = QColor("#2a3849")
        axis = QColor("#647b92")
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        for y in _ticks(self._low, self._high, min(8, int(plot.height() / 22))):
            row = round(py(y))
            painter.setPen(axis if y == 0 else grid)
            painter.drawLine(int(plot.left()), row, int(plot.right()), row)
            painter.setPen(muted)
            painter.drawText(2, row - 9, 59, 18, right, f"{y:.4g}")

        ticks = (first,)
        if first != last:
            ticks = tuple(_ticks(first, last, int(plot.width() / 82)))
            if len(ticks) < 2:
                ticks = (first, 0, last) if first < 0 < last else (first, last)
        for x in ticks:
            column = round(px(x))
            painter.setPen(axis if x == 0 else grid)
            painter.drawLine(column, int(plot.top()), column, int(plot.bottom()))
            painter.setPen(muted)
            painter.drawText(column - 41, int(plot.bottom()) + 4, 82, 18, center, f"{x:.5g}")
        painter.setPen(muted)
        label = painter.fontMetrics().elidedText(
            self._xlabel, Qt.TextElideMode.ElideRight, int(plot.width())
        )
        painter.drawText(int(plot.left()), self.height() - 22, int(plot.width()), 19, center, label)

        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        columns = [px(x) for x in self._xs]
        dense = len(columns) * 8 > plot.width()
        for trace, color in zip(self._traces, COLORS):
            points = QPolygonF([QPointF(x, py(y)) for x, y in zip(columns, trace)])
            if self._stems:
                stem = QColor(color)
                stem.setAlpha(60 if dense else 150)
                painter.setPen(QPen(stem, 1.2))
                for i, point in enumerate(points):
                    if i in self._omitted:
                        continue
                    painter.drawLine(QPointF(point.x(), py(0)), point)
            if self._stems or len(columns) == 1:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(color))
                radius = 1.2 if dense else 2.8
                for i, point in enumerate(points):
                    if i in self._omitted:
                        continue
                    painter.drawEllipse(point, radius, radius)
            else:
                painter.setPen(QPen(QColor(color), 1.8))
                painter.drawPolyline(points)

        if self._marks:
            painter.setPen(QPen(QColor(COLORS[1]), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for i in self._marks:
                painter.drawEllipse(QPointF(columns[i], py(self._traces[0][i])), 6.5, 6.5)

        if self._selected is not None:
            x = columns[self._selected]
            painter.setPen(QPen(QColor("#e4ebf5"), 1.2, Qt.PenStyle.DashLine))
            painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
            if self._selected in self._omitted:
                return
            painter.setPen(QPen(QColor(_BACKGROUND), 1.5))
            for trace, color in zip(self._traces, COLORS):
                painter.setBrush(QColor(color))
                painter.drawEllipse(QPointF(x, py(trace[self._selected])), 4.8, 4.8)
