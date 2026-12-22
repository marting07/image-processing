"""Integración de vecindades con la ventana y el proceso de cálculo real."""

import os
from time import monotonic
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow


class NeighborhoodWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def open_panel(self, source):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.app.processEvents()
        self.win._loaded("Sintética", source.copy())
        self.win.experiment_button.click()
        panel = self.win.experiment
        panel.neighborhood_button.click()
        self.assertTrue(panel.buttons["mean"].isVisible())
        self.assertEqual(panel.state.operation, "mean")
        self.assertEqual(panel.size_box.currentData(), 3)
        self.assertEqual(panel.border_box.currentData(), "replicate")
        return panel

    def wait_until(self, ready):
        deadline = monotonic() + 15
        while monotonic() < deadline:
            if self.win.worker.future is None and ready():
                return
            QTest.qWait(10)
        self.fail(f"Tiempo agotado esperando la actualización. {self.win.status.text()}")

    def select(self, box, value):
        index = box.findData(value)
        self.assertGreaterEqual(index, 0, value)
        box.setCurrentIndex(index)

    def apply_filter(self, panel):
        panel.apply_button.click()
        self.wait_until(lambda: panel.promote_button.isEnabled())
        return panel.state.result

    def test_mean_impulse_and_histograms(self):
        source = np.zeros((5, 5), dtype=np.uint8)
        source[2, 2] = 180
        expected = np.zeros_like(source)
        expected[1:4, 1:4] = 20
        panel = self.open_panel(source)
        panel.histogram_button.click()
        np.testing.assert_array_equal(self.apply_filter(panel), expected)
        self.wait_until(lambda: panel.counts is not None)
        (before,), (after,) = panel.counts
        self.assertEqual((before[0], before[180], sum(before)), (24, 1, 25))
        self.assertEqual((after[0], after[20], sum(after)), (16, 9, 25))
        np.testing.assert_array_equal(panel.state.input, source)

    def test_corner_distinguishes_all_three_borders(self):
        panel = self.open_panel(np.array([[9, 18], [36, 81]], dtype=np.uint8))
        for border, expected in (("replicate", 25), ("zero", 16), ("reflect", 49)):
            with self.subTest(border=border):
                self.select(panel.border_box, border)
                self.assertFalse(panel.promote_button.isEnabled())
                self.assertEqual(self.apply_filter(panel)[0, 0], expected)

    def test_promoted_binomial_then_brightness_and_reset(self):
        source = np.zeros((3, 3, 3), dtype=np.uint8)
        source[1, 1] = (160, 80, 16)
        panel = self.open_panel(source)
        panel.buttons["binomial"].click()
        filtered = self.apply_filter(panel)
        np.testing.assert_array_equal(filtered[1, 1], [40, 20, 4])
        panel.promote_button.click()
        panel.intensity_button.click()
        self.assertEqual(panel.state.operation, "brightness")
        panel.delta.setValue(10)
        np.testing.assert_array_equal(self.apply_filter(panel)[1, 1], [50, 30, 14])
        np.testing.assert_array_equal(panel.state.input, filtered)
        np.testing.assert_array_equal(panel.state.original, source)

        panel.neighborhood_button.click()
        self.select(panel.size_box, 15)
        self.select(panel.border_box, "zero")
        panel.reset_button.click()
        self.assertEqual(panel.state.operation, "brightness")
        self.assertEqual(panel.delta.value(), 0)
        self.assertIsNone(panel.state.result)
        np.testing.assert_array_equal(panel.state.input, source)
        panel.neighborhood_button.click()
        self.assertEqual(panel.state.operation, "mean")
        self.assertEqual(panel.size_box.currentData(), 3)
        self.assertEqual(panel.border_box.currentData(), "replicate")

    def test_rapid_changes_discard_pending_result(self):
        source = np.array([[90]], dtype=np.uint8)
        panel = self.open_panel(source)
        sizes = panel.size_box
        self.assertEqual(sorted(sizes.itemData(i) for i in range(sizes.count())),
                         list(range(1, 16, 2)))
        self.select(panel.border_box, "zero")
        self.select(sizes, 1)
        np.testing.assert_array_equal(self.apply_filter(panel), source)
        self.select(sizes, 5)
        self.assertFalse(panel.promote_button.isEnabled())
        panel.apply_button.click()
        self.assertIsNotNone(self.win.worker.future)
        # Reemplazar la solicitud antes de que Qt entregue el cálculo de 5 × 5.
        self.select(sizes, 7)
        self.select(sizes, 3)
        self.wait_until(lambda: panel.state.preview is not None)
        np.testing.assert_array_equal(panel.state.preview, [[10]])
        np.testing.assert_array_equal(panel.state.result, source)
        self.assertFalse(panel.promote_button.isEnabled())

    def test_preview_samples_centers_but_includes_unsampled_neighbors(self):
        source = np.zeros((3, 641), dtype=np.uint8)
        source[1, 639] = 180  # El muestreo previo al filtrado perdería el impulso.
        panel = self.open_panel(source)
        self.wait_until(lambda: panel.state.preview is not None)
        preview = panel.state.preview.copy()
        expected = np.zeros((2, 321), dtype=np.uint8)
        expected[:, -2:] = 20
        np.testing.assert_array_equal(preview, expected)
        self.assertFalse(panel.promote_button.isEnabled())
        result = self.apply_filter(panel)
        self.assertEqual(result.shape, source.shape)
        np.testing.assert_array_equal(preview, result[::2, ::2])

    def test_detail_follows_preview_coordinates_and_invalidates_on_change(self):
        image = np.zeros((3, 641), dtype=np.uint8)
        image[1, 639] = 180
        panel = self.open_panel(image)
        self.wait_until(lambda: panel.detail_button.isEnabled())
        panel.left.pixelSelected.emit(320, 1)
        readings = []

        def read_detail():
            dialog = self.app.activeModalWidget()
            if dialog is not None:
                readings.append((dialog.table.horizontalHeaderItem(1).text(),
                                 dialog.table.verticalHeaderItem(1).text(),
                                 dialog.summary.text()))
                dialog.accept()

        QTimer.singleShot(25, read_detail)
        panel.detail_button.click()
        self.assertEqual(len(readings), 1)
        x, y, formula = readings[0]
        self.assertEqual((x, y), ("640", "2"))
        self.assertIn("180 ÷ 9", formula)
        self.assertIn("20", formula)
        self.select(panel.border_box, "reflect")
        self.assertFalse(panel.detail_button.isEnabled())
        panel.cancel_button.click()
        self.assertFalse(panel.detail_button.isEnabled())
        self.assertFalse(panel.promote_button.isEnabled())

    def test_cancelling_keeps_previous_label_and_active_input(self):
        image = np.full((7, 7), 90, dtype=np.uint8)
        panel = self.open_panel(image)
        self.apply_filter(panel)
        self.select(panel.border_box, "zero")
        panel.apply_button.click()
        panel.cancel_button.click()
        self.wait_until(lambda: not panel.cancel_button.isEnabled())
        self.assertIn("Réplica", panel.output_title.text())
        self.assertFalse(panel.detail_button.isEnabled())
        self.assertFalse(panel.state.can_promote)
        np.testing.assert_array_equal(panel.state.input, image)
        self.assertEqual(self.apply_filter(panel)[0, 0], 40)
