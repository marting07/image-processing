"""Geometría desde los controles de Qt y con el proceso de cálculo real."""

import os
from time import monotonic
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.app.window import MainWindow


class GeometryWindowTests(unittest.TestCase):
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
        panel.geometry_button.click()
        self.assertEqual(panel.state.operation, "geometry")
        self.assertTrue(panel.geometry_controls.method.isVisible())
        self.assertTrue(panel.geometry_controls.interpolation.isVisible())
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

    def apply(self, panel):
        self.assertTrue(panel.apply_button.isEnabled())
        panel.apply_button.click()
        self.wait_until(lambda: panel.promote_button.isEnabled())
        return panel.state.result

    def test_identity_then_clockwise_quarter_turn(self):
        source = np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]], dtype=np.uint8)
        panel = self.open_panel(source)
        method = panel.geometry_controls.method
        self.select(method, "identity")
        np.testing.assert_array_equal(self.apply(panel), source)
        self.select(method, "rotation")
        self.assertFalse(panel.promote_button.isEnabled())
        panel.slider.setValue(90)
        self.assertEqual(panel.delta.value(), 90)
        self.assertEqual(panel.state.geometry.amount, 90)
        np.testing.assert_array_equal(self.apply(panel), [[7, 4, 1], [8, 5, 2], [9, 6, 3]])
        np.testing.assert_array_equal(panel.state.input, source)

    def test_interpolation_changes_half_pixel_samples(self):
        panel = self.open_panel(np.array([[0, 40, 100]], dtype=np.uint8))
        self.select(panel.geometry_controls.method, "scale")
        panel.delta.setValue(200)
        self.select(panel.geometry_controls.interpolation, "bilinear")
        np.testing.assert_array_equal(self.apply(panel), [[20, 40, 70]])
        self.select(panel.geometry_controls.interpolation, "nearest")
        self.assertFalse(panel.promote_button.isEnabled())
        self.assertEqual(panel.state.geometry.interpolation, "nearest")
        np.testing.assert_array_equal(self.apply(panel), [[40, 40, 100]])

    def test_decimal_scale_inspector_matches_pixel(self):
        from image_processing.app.geometry import SamplingDialog

        source = np.array([[0, 3, 6, 9, 12, 15, 18]], dtype=np.uint8)
        panel = self.open_panel(source)
        self.select(panel.geometry_controls.method, "scale")
        self.select(panel.geometry_controls.interpolation, "bilinear")
        panel.delta.setValue(120)
        self.assertEqual(self.apply(panel)[0, 0], 2)
        detail = SamplingDialog(source, panel.state.geometry, 0, 0, self.win)
        self.assertIn("Suma = 1.5", detail.summary.text())
        self.assertIn("Salida = 2", detail.summary.text())

    def test_translation_then_brightness_and_reset(self):
        source = np.array([[[10, 20, 250], [70, 80, 90]]], dtype=np.uint8)
        panel = self.open_panel(source)
        initial = panel.state.geometry
        self.select(panel.geometry_controls.method, "tx")
        self.select(panel.geometry_controls.interpolation, "nearest")
        panel.delta.setValue(1)
        self.assertEqual(panel.slider.value(), 1)
        shifted = self.apply(panel)
        np.testing.assert_array_equal(shifted, [[[0, 0, 0], [10, 20, 250]]])
        panel.promote_button.click()
        panel.intensity_button.click()
        self.assertEqual(panel.state.operation, "brightness")
        panel.delta.setValue(10)
        np.testing.assert_array_equal(self.apply(panel), [[[10, 10, 10], [20, 30, 255]]])
        np.testing.assert_array_equal(panel.state.input, shifted)
        np.testing.assert_array_equal(panel.state.original, source)

        panel.reset_button.click()
        self.assertEqual(panel.state.steps, 0)
        self.assertEqual(panel.state.operation, "brightness")
        self.assertIsNone(panel.state.result)
        np.testing.assert_array_equal(panel.state.input, source)
        panel.geometry_button.click()
        self.assertEqual(panel.state.geometry, initial)
        self.assertEqual(panel.geometry_controls.method.currentData(), initial.key)
        self.assertEqual(panel.geometry_controls.interpolation.currentData(),
                         initial.interpolation)
        self.assertEqual(panel.delta.value(), initial.amount)

    def test_cancel_and_replace_pending_translation(self):
        source = np.array([[10, 20, 30]], dtype=np.uint8)
        panel = self.open_panel(source)
        self.select(panel.geometry_controls.method, "tx")
        panel.delta.setValue(1)
        np.testing.assert_array_equal(self.apply(panel), [[0, 10, 20]])
        panel.delta.setValue(2)
        panel.apply_button.click()
        self.assertIsNotNone(self.win.worker.future)
        panel.cancel_button.click()
        self.wait_until(lambda: not panel.cancel_button.isEnabled())
        self.assertFalse(panel.promote_button.isEnabled())
        np.testing.assert_array_equal(panel.state.input, source)
        np.testing.assert_array_equal(panel.state.result, [[0, 10, 20]])

        panel.apply_button.click()
        self.assertIsNotNone(self.win.worker.future)
        # Cambiar dos veces antes de que Qt entregue la traslación de dos píxeles.
        panel.delta.setValue(-2)
        panel.delta.setValue(-1)
        self.wait_until(lambda: panel.state.preview is not None)
        np.testing.assert_array_equal(panel.state.preview, [[20, 30, 0]])
        np.testing.assert_array_equal(panel.state.result, [[0, 10, 20]])
        self.assertFalse(panel.promote_button.isEnabled())

    def test_preview_uses_odd_source_columns_for_even_destinations(self):
        source = np.zeros((3, 641), dtype=np.uint8)
        source[0, 1] = 90
        source[2, 639] = 180
        panel = self.open_panel(source)
        self.select(panel.geometry_controls.method, "tx")
        panel.delta.setValue(1)
        self.wait_until(lambda: panel.state.preview is not None)
        preview = panel.state.preview.copy()
        # Reducir primero la entrada descartaría ambos impulsos.
        expected = np.zeros((2, 321), dtype=np.uint8)
        expected[0, 1] = 90
        expected[1, 320] = 180
        np.testing.assert_array_equal(preview, expected)
        self.assertFalse(panel.promote_button.isEnabled())
        result = self.apply(panel)
        self.assertEqual(result.shape, source.shape)
        np.testing.assert_array_equal(preview, result[::2, ::2])

    def test_projective_preset_matches_inverse_example_and_both_markers(self):
        panel = self.open_panel(np.full((5, 501), 90, dtype=np.uint8))
        self.select(panel.geometry_controls.method, "perspective")
        self.apply(panel)
        self.assertAlmostEqual(panel.state.geometry.backward[2][0], .001)
        panel.right.pixelSelected.emit(250, 0)
        self.assertIn("200.000", panel.input_value.text())
        panel.left.pixelSelected.emit(200, 0)
        self.assertIn("[0, 250]", panel.output_value.text())
        self.assertTrue(panel.detail_button.isEnabled())

    def test_custom_map_and_breakdown_round_bilinear_at_end(self):
        from PyQt6.QtCore import QTimer
        panel = self.open_panel(np.array([[0, 10], [20, 30]], dtype=np.uint8))
        readings = []

        def configure_editor():
            editor = self.app.activeModalWidget()
            if editor is not None:
                editor.reset.click()
                editor.direct[2].setText("-0.25")
                editor.direct[5].setText("-0.5")
                editor.accept()
                if editor.isVisible():
                    editor.reject()

        def read_detail():
            detail = self.app.activeModalWidget()
            if detail is not None:
                readings.append(detail.summary.text())
                detail.accept()

        QTimer.singleShot(50, configure_editor)
        panel.geometry_controls.edit_button.click()
        self.assertEqual(panel.state.geometry.key, "custom")
        result = self.apply(panel)
        self.assertEqual(int(result[0, 0]), 13)
        panel.right.pixelSelected.emit(0, 0)
        self.assertIn("0.250, 0.500", panel.input_value.text())
        QTimer.singleShot(50, read_detail)
        panel.detail_button.click()
        self.assertIn("12.5", readings[0])
        self.assertIn("13", readings[0])
        panel.right.pixelSelected.emit(1, 1)
        self.assertIn("Fondo negro", panel.input_value.text())
        QTimer.singleShot(50, read_detail)
        panel.detail_button.click()
        self.assertIn("Fondo negro", readings[1])

    def test_cancel_singular_matrix_preserves_active_result(self):
        from PyQt6.QtCore import QTimer
        panel = self.open_panel(np.full((3, 3), 120, dtype=np.uint8))
        result = self.apply(panel)
        initial = panel.state.geometry
        statuses = []

        def try_singular():
            editor = self.app.activeModalWidget()
            if editor is not None:
                editor.reset.click()
                editor.direct[0].setText("0")
                statuses.append(editor.confirm.isEnabled())
                editor.reject()

        QTimer.singleShot(50, try_singular)
        self.select(panel.geometry_controls.method, "custom")
        self.assertEqual(statuses, [False])
        self.assertEqual(panel.geometry_controls.method.currentData(), initial.key)
        self.assertEqual(panel.state.geometry, initial)
        self.assertIs(result, panel.state.result)
        self.assertTrue(panel.promote_button.isEnabled())
