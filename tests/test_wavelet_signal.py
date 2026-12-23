"""Recorrido de la pestaña Haar 1D con las dos entradas de los apuntes."""

from itertools import batched
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtGui import QTextDocument
from PyQt6.QtWidgets import QApplication, QPushButton

from image_processing.app.wavelet_signal import SignalExample


class SignalExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.panel = SignalExample()
        self.addCleanup(self.panel.close)
        self.panel.resize(1080, 600)
        self.panel.show()

    def rows(self):
        document = QTextDocument()
        document.setHtml(self.panel.table.text())
        cells = document.toPlainText().strip().splitlines()
        return {name: tuple(map(float, values))
                for name, *values in batched(cells[9:], 9, strict=True)}

    def test_steps_and_alternative_ending(self):
        panel = self.panel
        rows = self.rows()
        self.assertEqual(rows["Análisis 3"], (35, -3, 16, 10, 8, -8, 0, 12))
        self.assertEqual(rows["Inversa 3"], rows["Análisis 2"])
        self.assertEqual(rows["Inversa 2"], rows["Análisis 1"])
        self.assertEqual(rows["Inversa 1"], rows["Entrada"])
        panel.ending.setCurrentIndex(panel.ending.findData(10))
        self.assertEqual(self.rows()["Análisis 3"], (34.25, -2.25, 16, 11.5, 8, -8, 0, 15))
        self.assertIn("7 → 10, 10", panel.plot.accessibleDescription())
        for levels in (1, 2, 3):
            panel.levels.setValue(levels)
            rows = self.rows()
            self.assertEqual(len(rows), 2 * levels + 2)
            self.assertEqual(rows["Inversa 1"], rows["Entrada"])
            self.assertIn("RMSE  0", panel.metrics.text())

    def test_presets_and_selected_sample(self):
        panel = self.panel
        buttons = {button.text(): button for button in panel.findChildren(QPushButton)}
        panel.plot.sampleSelected.emit(2)
        for t, expected, count, error in (
            (4, (59, 43, 11, 27, 45, 45, 37, 13), 6, "3"),
            (9, (51, 51, 19, 19, 45, 45, 37, 13), 4, "6.40312"),
            (0, (56, 40, 8, 24, 48, 48, 40, 16), 7, "0"),
        ):
            buttons[f"T = {t}"].click()
            self.assertEqual(panel.graph.series[1], expected)
            self.assertEqual(self.rows()["Inversa 1"], expected)
            self.assertIn(f"2 → 8, {expected[2]}", panel.plot.accessibleDescription())
            self.assertIn(f"7 → {count} de 8\nRMSE  {error}", panel.metrics.text())

    def test_threshold_at_detail_magnitude(self):
        panel = self.panel
        panel.ending.setCurrentIndex(panel.ending.findData(10))
        panel.threshold.setValue(2.25)
        self.assertEqual(self.rows()["T = 2.25"], (34.25, 0, 16, 11.5, 8, -8, 0, 15))
        panel.threshold.setValue(16)
        self.assertEqual(panel.graph.series[1], (34.25,) * 8)
        panel.levels.setValue(1)
        self.assertEqual(panel.graph.series[1], (48, 48, 16, 16, 48, 48, 25, 25))
