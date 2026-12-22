"""Experimentos desde los controles de la ventana y con el proceso de cálculo real."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow


class ExperimentWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.app.processEvents()
        self.source = np.full((3, 5), 100, dtype=np.uint8)
        self.win._loaded("Constante", self.source.copy())
        self.win.experiment_button.click()
        self.panel = self.win.experiment
        self.assertTrue(self.panel.isVisible())

    def wait_for_idle(self, *, preview=False):
        deadline = monotonic() + 15
        while monotonic() < deadline:
            if self.win.worker.future is None and (
                not preview or self.panel.state.preview is not None
            ):
                return
            QTest.qWait(10)
        target = "la vista previa" if preview else "el cálculo"
        self.fail(f"Tiempo agotado esperando {target}. {self.win.status.text()}")

    def assert_constant(self, image, value):
        np.testing.assert_array_equal(image, np.full_like(self.source, value))

    def apply_and_check(self, expected):
        self.assertTrue(self.panel.apply_button.isEnabled())
        self.panel.apply_button.click()
        self.wait_for_idle()
        self.assert_constant(self.panel.state.result, expected)
        self.assertTrue(self.panel.state.can_promote)
        self.assertTrue(self.panel.promote_button.isEnabled())

    def promote_brightness(self):
        self.panel.brightness_button.click()
        self.panel.delta.setValue(20)
        self.apply_and_check(120)
        self.panel.promote_button.click()
        self.assert_constant(self.panel.state.input, 120)
        self.assertEqual(self.panel.state.steps, 1)
        self.assertIsNone(self.panel.state.result)
        self.assertFalse(self.panel.state.can_promote)

    def test_chain_survives_inspection_and_reset_restores_original(self):
        self.promote_brightness()
        self.win.experiment_button.click()
        self.assertFalse(self.panel.isVisible())
        np.testing.assert_array_equal(self.win.session.original, self.source)
        self.win.experiment_button.click()
        self.assertTrue(self.panel.isVisible())
        self.assert_constant(self.panel.state.input, 120)
        self.assertEqual(self.panel.state.steps, 1)
        self.panel.negative_button.click()
        self.wait_for_idle(preview=True)
        self.assert_constant(self.panel.state.preview, 135)
        self.apply_and_check(135)
        self.assert_constant(self.panel.state.input, 120)
        self.assert_constant(self.panel.state.original, 100)

        self.panel.reset_button.click()
        self.assert_constant(self.panel.state.input, 100)
        self.assertEqual(self.panel.state.steps, 0)
        self.assertEqual(self.panel.state.operation, "brightness")
        self.assertEqual(self.panel.delta.value(), 0)
        self.assertIsNone(self.panel.state.result)
        self.assertIsNone(self.panel.state.preview)
        self.assertFalse(self.panel.promote_button.isEnabled())

    def test_preview_and_reapplying_do_not_accumulate_without_promotion(self):
        self.panel.brightness_button.click()
        self.panel.delta.setValue(20)
        self.wait_for_idle(preview=True)
        self.assert_constant(self.panel.state.preview, 120)
        self.assertIsNone(self.panel.state.result)
        self.assertFalse(self.panel.promote_button.isEnabled())
        self.apply_and_check(120)

        self.panel.delta.setValue(30)
        self.assertFalse(self.panel.state.can_promote)
        self.assertFalse(self.panel.promote_button.isEnabled())
        self.panel.promote_button.click()
        self.wait_for_idle(preview=True)
        self.assert_constant(self.panel.state.preview, 130)
        self.assert_constant(self.panel.state.result, 120)
        self.assert_constant(self.panel.state.input, 100)
        self.apply_and_check(130)

        self.panel.negative_button.click()
        self.assertFalse(self.panel.state.can_promote)
        self.assertFalse(self.panel.promote_button.isEnabled())
        self.apply_and_check(155)
        self.assert_constant(self.panel.state.input, 100)
        self.assertEqual(self.panel.state.steps, 0)

    def test_cancel_before_worker_delivery_preserves_promoted_input(self):
        self.promote_brightness()
        self.panel.negative_button.click()
        self.panel.apply_button.click()
        # Qt no procesa el temporizador de entrega entre ambos clics.
        self.assertIsNotNone(self.win.worker.future)
        self.assertTrue(self.panel.cancel_button.isEnabled())
        self.panel.cancel_button.click()
        self.wait_for_idle()
        self.assert_constant(self.panel.state.original, 100)
        self.assert_constant(self.panel.state.input, 120)
        self.assertEqual(self.panel.state.steps, 1)
        self.assertIsNone(self.panel.state.result)
        self.assertFalse(self.panel.state.can_promote)
        self.assertFalse(self.panel.promote_button.isEnabled())

    def test_failed_load_preserves_chain_and_new_load_replaces_it(self):
        self.promote_brightness()
        self.panel.negative_button.click()
        self.apply_and_check(135)
        with TemporaryDirectory() as directory:
            self.win.open_path(Path(directory) / "ausente.png")
            self.wait_for_idle()
        self.assertIn("Error", self.win.status.text())
        self.assert_constant(self.panel.state.original, 100)
        self.assert_constant(self.panel.state.input, 120)
        self.assert_constant(self.panel.state.result, 135)
        self.assertEqual(self.panel.state.steps, 1)
        self.assertTrue(self.panel.state.can_promote)

        self.win.generate("impulse", 5, 5)
        self.wait_for_idle()
        if not self.panel.isVisible():
            self.win.experiment_button.click()
        expected = np.zeros((5, 5), dtype=np.uint8)
        expected[2, 2] = 180
        np.testing.assert_array_equal(self.panel.state.original, expected)
        np.testing.assert_array_equal(self.panel.state.input, expected)
        self.assertEqual(self.panel.state.steps, 0)
        self.assertIsNone(self.panel.state.result)
        self.assertFalse(self.panel.state.can_promote)

    def test_sampled_rgb_and_full_result_use_original_coordinates(self):
        source = np.zeros((481, 641, 3), dtype=np.uint8)
        source[480, 640] = (250, 72, 10)
        self.win._loaded("RGB", source)
        panel = self.panel
        panel.slider.setValue(20)
        self.wait_for_idle(preview=True)
        self.assertEqual(panel.delta.value(), 20)
        self.assertEqual(panel.state.preview.shape, (241, 321, 3))
        panel.right.pixelSelected.emit(320, 240)
        self.assertIn("[480, 640]", panel.input_value.text())
        self.assertIn("(250, 72, 10)", panel.input_value.text())
        self.assertIn("(255, 92, 30)", panel.output_value.text())
        panel.left.actual_size()
        self.assertEqual(panel.right.zoom_factor, 1.0)
        panel.apply_button.click()
        self.wait_for_idle()
        self.assertEqual(panel.state.result.shape, source.shape)
        self.assertIn("[480, 640]", panel.output_value.text())
        self.assertIn("(255, 92, 30)", panel.output_value.text())
        np.testing.assert_array_equal(panel.state.result[480, 640], [255, 92, 30])
        np.testing.assert_array_equal(panel.state.input, source)

    def test_cancel_restores_label_and_value_without_enabling_stale_result(self):
        panel = self.panel
        panel.delta.setValue(20)
        self.apply_and_check(120)
        panel.negative_button.click()
        self.wait_for_idle(preview=True)
        self.assertIn("155", panel.output_value.text())
        panel.apply_button.click()
        panel.cancel_button.click()
        self.wait_for_idle()
        self.assertIn("Brillo +20", panel.output_title.text())
        self.assertIn("120", panel.output_value.text())
        self.assertFalse(panel.promote_button.isEnabled())

    def test_replacement_during_pending_preview_discards_old_source(self):
        self.panel.delta.setValue(10)
        self.win.generate("ramp", 256, 4)
        self.wait_for_idle()
        QTest.qWait(150)
        self.assertEqual(self.panel.state.input.shape, (4, 256))
        self.assertEqual(self.panel.state.input[0, 100], 100)
        self.assertIsNone(self.panel.state.preview)
        self.assertEqual(self.panel.delta.value(), 0)
        self.assertTrue(self.panel.apply_button.isEnabled())
