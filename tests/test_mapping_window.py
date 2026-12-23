"""Prácticas de geometría con la ventana real y datos generados localmente."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.images import to_qimage
from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.mappings import compare_maps
from image_processing.operations.matrix import affine
from validation.reference import apply, select, wait


class MappingTests(unittest.TestCase):
    def test_black_pixels_are_not_holes(self):
        image = np.zeros((4, 6), np.uint8)
        data = compare_maps(image, affine(6, 4), "bilinear", "floor")
        self.assertFalse(data.mask.any())
        self.assertEqual(data.direct.holes, 0)
        self.assertFalse(data.backward.any())


class MappingWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.app.processEvents()
        self.source = waves(96, 80)
        self.win._loaded("Ondas", self.source.copy())
        self.win.experiment_button.click()
        self.panel = self.win.experiment
        self.panel.geometry_button.click()
        self.panel.delta.setValue(18)
        self.previous = apply(self.panel)
        self.panel.geometry_controls.explore.click()
        self.d = self.panel.mapping_dialog
        self.finish()

    def finish(self):
        wait(self.win.worker, "práctica de geometría")
        self.assertIsNotNone(self.d.data, self.d.status.text())
        return self.d.data

    def test_coverage_and_explicit_chaining_without_marks(self):
        d = self.d
        f = d.data.direct
        self.assertEqual(set(d.data.mask.flat), {0, 1, 2, 3})
        self.assertEqual(np.count_nonzero(d.data.mask == 1), d.data.interior)
        self.assertEqual(np.count_nonzero(d.data.mask == 2), f.collisions)
        self.assertEqual(np.count_nonzero(f.counts == 0), f.holes)
        d.mark.click()
        d.mark.click()
        d.output.setCurrentIndex(1)
        d.promote.click()
        np.testing.assert_array_equal(self.panel.state.input, f.image)
        np.testing.assert_array_equal(self.win.session.original, self.source)
        self.assertEqual(self.panel.state.steps, 1)
        self.assertIsNone(self.panel.state.result)
        with self.assertRaises(ValueError):
            self.panel.state.use_mapped_image(f.image[:-1])

    def test_tiny_example_and_rounding(self):
        d = self.d
        d.scene.setCurrentIndex(1)
        self.assertIsNone(d.data)
        d.run.click()
        first = self.finish()
        self.assertFalse(d.promote.isEnabled())
        self.assertEqual(first.direct.holes, 12)
        self.assertEqual(first.interior, 12)
        self.assertEqual(first.direct.image[0, 2], 0)
        select(d.rounding, "nearest")
        d.run.click()
        second = self.finish()
        self.assertEqual(second.direct.image[0, 2], 2)
        np.testing.assert_array_equal(first.backward, second.backward)
        d.reject()
        self.assertIs(self.panel.state.result, self.previous)

    def test_polar_view_matches_selected_output(self):
        d = self.d
        select(d.mode, "polar")
        data = self.finish()
        expected = np.abs(data.restored.astype(int) - self.source).mean()
        self.assertAlmostEqual(data.mae, expected)
        d.right.pixelSelected.emit(0, 1)
        d.left.pixelSelected.emit(45, 38)
        d.reconstruction.click()
        self.assertEqual(d.output.currentIndex(), 1)
        d.output.setCurrentIndex(0)
        self.assertFalse(d.reconstruction.isChecked())
        d.output.setCurrentIndex(1)
        self.assertTrue(d.reconstruction.isChecked())
        d.promote.click()
        np.testing.assert_array_equal(self.panel.state.input, data.restored)

    def test_reserve_changes_only_validation_and_transfers_matrix(self):
        d = self.d
        select(d.mode, "points")
        first = self.finish()
        self.assertLess(first.check_rmse, 1e-8)
        item = d.pairs.table.item(4, 2)
        item.setText(str(float(item.text()) + 4))
        self.assertFalse(d.use_h.isEnabled())
        d.run.click()
        second = self.finish()
        self.assertEqual(first.fit, second.fit)
        self.assertAlmostEqual(second.check_rmse, 8 ** 0.5)
        d.use_h.click()
        self.assertEqual(self.panel.state.geometry.key, "custom")
        np.testing.assert_array_equal(apply(self.panel), second.image)
        np.testing.assert_array_equal(self.panel.state.input, self.source)

    def test_invalid_pairs_then_recovery(self):
        d = self.d
        select(d.mode, "points")
        self.finish()
        d.pairs.table.item(0, 4).setCheckState(Qt.CheckState.Checked)
        d.run.click()
        wait(self.win.worker, "faltan controles")
        self.assertIn("cuatro", d.status.text())
        self.assertFalse(d.promote.isEnabled())
        d.pairs.table.item(0, 0).setText("nan")
        d.run.click()
        self.assertIn("finitas", d.status.text())
        d.pairs.reset.click()
        d.run.click()
        self.finish()

    def test_target_dimensions_and_clicks(self):
        d = self.d
        select(d.mode, "points")
        self.finish()
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "destino.png")
            for source in (self.source[:-1], self.source):
                self.assertTrue(to_qimage(source).save(path))
                d.set_file(path)
                wait(self.win.worker, "destino")
                if source is not self.source:
                    self.assertIn("ancho", d.status.text())
                    self.assertIsNone(d.target)
        self.assertIsNotNone(d.target)
        self.assertEqual(len(d.pairs.pairs()), 4)
        d.pairs.add.click()
        d.left.pixelSelected.emit(19, 32)
        d.right.pixelSelected.emit(22, 39)
        self.assertEqual(d.pairs.pairs()[4].source, (19, 32))
        self.assertEqual(d.pairs.pairs()[4].target, (22, 39))
        d.pairs.remove.click()
        d.run.click()
        self.assertIsNone(self.finish().check_rmse)
        d.preview.click()
        self.assertEqual(d.right_title.text(), "Destino")

    def test_cancel_and_close_preserve_previous_result(self):
        d = self.d
        select(d.mode, "polar")
        d.cancel.click()
        self.assertIsNone(d.data)
        self.assertFalse(d.promote.isEnabled())
        d.run.click()
        d.reject()
        wait(self.win.worker, "cerrar")
        self.assertIsNone(self.panel.mapping_dialog)
        self.assertIs(self.panel.state.result, self.previous)
        np.testing.assert_array_equal(self.panel.state.input, self.source)

    def test_selection_keeps_center_of_number_readable(self):
        d = self.d
        d.scene.setCurrentIndex(1)
        d.run.click()
        self.finish()
        view = d.right
        self.assertGreaterEqual(view.zoom_factor, 24)
        center = view._origin()
        x = round(center.x() + 2.5 * view.zoom_factor)
        y = round(center.y() + 0.5 * view.zoom_factor)

        def digit():
            return view.grab().toImage().copy(
                round((x-8) * view.devicePixelRatio()), round((y-8) * view.devicePixelRatio()),
                round(16 * view.devicePixelRatio()), round(16 * view.devicePixelRatio()),
            )

        selected = digit()
        view.pixelSelected.emit(3, 0)
        self.assertEqual(selected, digit())
