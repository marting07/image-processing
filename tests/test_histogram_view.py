"""Inspección de histogramas sintéticos sin pantalla."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.histogram import HistogramView


def peak(level):
    return tuple(7 if i == level else 0 for i in range(256))


RGB = (peak(0), peak(128), peak(255))


class HistogramViewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.view = HistogramView()
        self.addCleanup(self.view.close)
        self.view.resize(430, 125)
        self.view.show()
        self.app.processEvents()
        QTest.mouseMove(self.view, QPoint(5, 5))

    def move_in_plot(self, x):
        # A escala 2× el escritorio virtual puede medir solo 400 puntos de ancho.
        # Enviar el movimiento local permite recorrer también el extremo derecho.
        point = QPointF(x, 60)
        event = QMouseEvent(
            QEvent.Type.MouseMove, point, self.view.mapToGlobal(point),
            Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
        )
        self.app.sendEvent(self.view, event)

    def test_inspect_rgb_and_return_to_totals(self):
        self.view.set_counts(RGB, "all")
        totals = self.view.accessibleDescription()
        self.assertEqual(totals, "Total · R 7 · G 7 · B 7")
        for width in (430, 550):
            self.view.resize(width, 125)
            for x, label in (
                (16, "Nivel 0 · R 7 · G 0 · B 0"),
                (width // 2, "Nivel 128 · R 0 · G 7 · B 0"),
                (width - 17, "Nivel 255 · R 0 · G 0 · B 7"),
                (5, totals),
            ):
                self.move_in_plot(x)
                self.assertEqual(self.view.accessibleDescription(), label)

    def test_channel_colors_and_selection(self):
        for i, channel in enumerate("rgb"):
            self.view.set_counts(RGB, channel)
            self.assertEqual(self.view.accessibleDescription(), f"Total · {channel.upper()} 7")
            pixmap = self.view.grab()
            image = pixmap.toImage()
            for j, x in enumerate((16, 215, 413)):
                color = image.pixelColor(QPoint(x, 60) * pixmap.devicePixelRatio())
                self.assertEqual(color.getRgb()[i] > 200, i == j)

    def test_gray_ignores_channel_and_clear_discards_reading(self):
        self.view.set_counts((tuple(range(256)),), "b")
        self.assertEqual(self.view.accessibleDescription(), "Total · Gris 32640")
        QTest.mouseMove(self.view, QPoint(215, 60))
        self.assertEqual(self.view.accessibleDescription(), "Nivel 128 · Gris 128")
        self.view.clear()
        QTest.mouseMove(self.view, QPoint(16, 60))
        self.assertEqual(self.view.accessibleDescription(), "En espera del histograma")

    def test_log_mode_preserves_exact_readings_across_both_panels(self):
        other = HistogramView()
        self.addCleanup(other.close)
        self.view.levelChanged.connect(other.inspect)
        self.view.set_counts(RGB, "g")
        other.set_counts((peak(128),), "all")
        self.view.set_logarithmic(True)
        self.move_in_plot(215)
        self.assertEqual(self.view.accessibleDescription(), "Nivel 128 · G 7")
        self.assertEqual(other.accessibleDescription(), "Nivel 128 · Gris 7")
        self.app.sendEvent(self.view, QEvent(QEvent.Type.Leave))
        self.assertEqual(other.accessibleDescription(), "Total · Gris 7")
