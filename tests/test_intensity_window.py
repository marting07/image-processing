"""Controles de intensidad e histogramas con Qt y el proceso de cálculo real."""

import os
from time import monotonic
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow


def bins(frequencies):
    return tuple(frequencies.get(level, 0) for level in range(256))


class IntensityWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.app.processEvents()

    def open_panel(self, source):
        self.win._loaded("Sintética", source)
        self.win.experiment_button.click()
        self.panel = self.win.experiment
        self.assertTrue(self.panel.isVisible())
        return self.panel

    def wait_until(self, ready):
        deadline = monotonic() + 15
        while monotonic() < deadline:
            if self.win.worker.future is None and ready():
                return
            QTest.qWait(10)
        self.fail(f"Tiempo agotado esperando la actualización. {self.win.status.text()}")

    def assert_controls(self, low, high, value):
        for control in (self.panel.delta, self.panel.slider):
            self.assertTrue(control.isEnabled())
            self.assertEqual((control.minimum(), control.maximum()), (low, high))
            self.assertEqual(control.value(), value)

    def test_each_method_remembers_its_setting_until_reset(self):
        panel = self.open_panel(np.array([[100]], dtype=np.uint8))
        panel.delta.setValue(-30)
        panel.contrast_button.click()
        self.assert_controls(0, 300, 100)
        panel.slider.setValue(290)
        self.assert_controls(0, 300, 290)
        panel.threshold_button.click()
        self.assert_controls(0, 255, 128)
        panel.delta.setValue(42)
        self.assert_controls(0, 255, 42)
        panel.negative_button.click()
        self.assertFalse(panel.delta.isEnabled())
        self.assertFalse(panel.slider.isEnabled())
        panel.brightness_button.click()
        self.assert_controls(-255, 255, -30)
        panel.contrast_button.click()
        self.assert_controls(0, 300, 290)
        panel.threshold_button.click()
        self.assert_controls(0, 255, 42)

        panel.reset_button.click()
        self.assert_controls(-255, 255, 0)
        panel.threshold_button.click()
        self.assert_controls(0, 255, 128)
        panel.contrast_button.click()
        self.assert_controls(0, 300, 100)

    def test_contrast_then_threshold_uses_promoted_rgb_input(self):
        source = np.array([[[60, 128, 200], [127, 129, 130]]], dtype=np.uint8)
        panel = self.open_panel(source.copy())
        panel.contrast_button.click()
        panel.delta.setValue(200)
        self.wait_until(lambda: panel.state.preview is not None)
        expected = [[[0, 128, 255], [126, 130, 132]]]
        np.testing.assert_array_equal(panel.state.preview, expected)
        self.assertFalse(panel.promote_button.isEnabled())
        panel.apply_button.click()
        self.wait_until(lambda: panel.promote_button.isEnabled())
        np.testing.assert_array_equal(panel.state.result, expected)
        panel.promote_button.click()
        panel.threshold_button.click()
        panel.slider.setValue(130)
        panel.apply_button.click()
        self.wait_until(lambda: panel.promote_button.isEnabled())
        np.testing.assert_array_equal(panel.state.result, [[[0, 0, 255], [0, 255, 255]]])
        np.testing.assert_array_equal(panel.state.input, expected)
        np.testing.assert_array_equal(panel.state.original, source)

    def test_rgb_histograms_follow_sampling_and_full_saturated_result(self):
        source = np.zeros((1, 641, 3), dtype=np.uint8)
        source[0, 1] = (10, 20, 30)  # Solo aparece a resolución completa.
        source[0, 640] = (250, 72, 10)
        panel = self.open_panel(source)
        panel.delta.setValue(20)
        self.wait_until(lambda: panel.state.preview is not None)
        self.assertIsNone(panel.counts)
        panel.histogram_button.click()
        self.wait_until(lambda: panel.counts is not None)
        self.assertEqual(panel.counts, (
            tuple(bins({0: 320, x: 1}) for x in (250, 72, 10)),
            tuple(bins({20: 320, x: 1}) for x in (255, 92, 30)),
        ))
        self.assertFalse(panel.promote_button.isEnabled())
        panel.apply_button.click()
        self.wait_until(lambda: panel.state.can_promote and panel.counts is not None)
        self.assertEqual(panel.counts, (
            tuple(bins({0: 639, x: 1, y: 1}) for x, y in ((10, 250), (20, 72), (30, 10))),
            tuple(bins({20: 639, x: 1, y: 1}) for x, y in ((30, 255), (40, 92), (50, 30))),
        ))

    def test_pending_calculation_cannot_replace_new_threshold_counts(self):
        panel = self.open_panel(np.array([[127, 128, 129]], dtype=np.uint8))
        panel.threshold_button.click()
        panel.apply_button.click()
        self.wait_until(lambda: panel.state.can_promote)
        panel.histogram_button.click()
        self.wait_until(lambda: panel.counts is not None)
        original = (bins({127: 1, 128: 1, 129: 1}),)
        self.assertEqual(panel.counts, (original, (bins({0: 1, 255: 2}),)))

        panel.delta.setValue(127)
        panel.apply_button.click()
        # Cambiar de nivel antes de que Qt entregue el resultado completo.
        self.assertIsNotNone(self.win.worker.future)
        panel.delta.setValue(129)
        self.wait_until(lambda: panel.state.preview is not None and panel.counts is not None)
        self.assertEqual(panel.counts, (original, (bins({0: 2, 255: 1}),)))
        self.assertFalse(panel.promote_button.isEnabled())
        np.testing.assert_array_equal(panel.state.preview, [[0, 0, 255]])
        np.testing.assert_array_equal(panel.state.result, [[0, 255, 255]])

    def test_grayscale_then_range_and_sigmoid_match_the_practice(self):
        panel = self.open_panel(np.array([[[0, 0, 0], [255, 0, 0], [255, 255, 255]]], dtype=np.uint8))
        panel.histogram_button.click()
        panel.buttons["gray"].click()
        panel.apply_button.click()
        self.wait_until(lambda: panel.state.can_promote and panel.counts is not None)
        self.assertEqual(tuple(map(len, panel.counts)), (3, 1))
        panel.promote_button.click()
        self.assertFalse(panel.buttons["gray"].isEnabled())
        self.assertFalse(panel.channel.isVisible())
        np.testing.assert_array_equal(panel.state.input, [[0, 85, 255]])
        for method, expected in (("range", [10, 23, 50]), ("sigmoid", [0, 0, 255])):
            panel.buttons[method].click()
            if method == "sigmoid":
                panel.delta.setValue(100)
            panel.apply_button.click()
            self.wait_until(lambda: panel.state.can_promote and panel.counts is not None)
            np.testing.assert_array_equal(panel.state.result, [expected])
            self.assertEqual(tuple(map(len, panel.counts)), (1, 1))
            self.assertEqual(sum(panel.counts[1][0]), 3)
        panel.reset_button.click()
        self.wait_until(lambda: panel.counts is not None)
        self.assertEqual(tuple(map(len, panel.counts)), (3, 3))
        self.assertTrue(panel.channel.isVisible())

    def test_histogram_options_do_not_repeat_calculation_or_change_counts(self):
        panel = self.open_panel(np.array([[[0, 1, 2], [0, 2, 1]]], dtype=np.uint8))
        panel.histogram_button.click()
        self.wait_until(lambda: panel.counts is not None)
        previous = panel.counts
        panel.channel.setCurrentIndex(panel.channel.findData("r"))
        panel.log_button.click()
        self.assertIsNone(self.win.worker.future)
        self.assertIs(panel.counts, previous)
        for chart in panel.charts:
            self.assertEqual(chart.accessibleDescription(), "Total · R 2")
        panel.histogram_button.click()
        self.assertIsNone(panel.counts)
        self.assertFalse(panel.charts[0].isVisible())
