"""Pruebas del diálogo con proceso real, imágenes sintéticas y cierre."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.images import to_qimage
from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.registration import estimate, prepare, region
from image_processing.operations.matrix import affine
from validation.checks import wait


class PairTests(unittest.TestCase):
    def test_estimation_is_independent_of_ground_truth(self):
        source = waves(96, 80)
        pair = prepare(source, truth=affine(96, 80, tx=3, ty=-2))
        external = prepare(source, moving=pair.moving)
        simulated = estimate(pair, "lm", 20)
        actual = estimate(external, "lm", 20)
        self.assertLess(simulated.corner_error, 0.01)
        self.assertIsNone(actual.corner_error)
        self.assertEqual(actual.fit, simulated.fit)
        np.testing.assert_array_equal(actual.comparison.aligned, simulated.comparison.aligned)

    def test_pair_contract_and_odd_crop(self):
        source = waves(517, 41)
        np.testing.assert_array_equal(region(source), source[:, 2:514])
        for options in ({}, {"truth": affine(517, 41), "moving": source},
                        {"moving": source[:, :516]}):
            with self.assertRaises(ValueError):
                prepare(source, **options)
        with self.assertRaises(ValueError):
            region(source[:31])


class RegistrationWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.assertFalse(self.win.registration_button.isEnabled())
        self.image = waves(96, 80)
        self.win._loaded("Prueba", self.image)

    def start(self):
        self.win.registration_button.click()
        wait(self.win.worker, "registro")
        return self.win.registration

    def test_reference_mapping_history_and_before(self):
        dialog = self.start()
        data = dialog.data
        self.assertLess(data.corner_error, 0.3)
        self.assertFalse(dialog.promote.isVisible())
        dialog.reference.pixelSelected.emit(43, 35)
        dialog.before.click()
        self.assertIn("Antes", dialog.title.text())
        dialog.amplify.click()
        self.assertIn("×8", dialog.title.text())
        self.assertIs(dialog.data, data)
        self.assertIn("(43, 35)", dialog.sample.text())
        dialog.moving.pixelSelected.emit(47, 38)
        self.assertNotEqual((dialog.x, dialog.y), (47, 38))
        rows = []

        def inspect():
            detail = self.app.activeModalWidget()
            rows.append(detail.table.rowCount())
            detail.reject()

        QTimer.singleShot(40, inspect)
        dialog.detail.click()
        self.assertEqual(rows, [len(data.fit.history)])
        dialog.method.setCurrentIndex(1)
        self.assertIsNone(dialog.data)
        self.assertFalse(dialog.before.isEnabled())
        self.assertFalse(dialog.detail.isEnabled())
        dialog.run.click()
        wait(self.win.worker, "Gauss–Newton")
        self.assertTrue(all(step.damping == 0 for step in dialog.data.fit.history))
        dialog.reject()
        self.assertIsNone(self.win.registration)

    def test_file_errors_recovery_and_explicit_promotion(self):
        self.win.experiment_button.click()
        panel = self.win.experiment
        panel.apply_button.click()
        wait(self.win.worker, "brillo")
        previous = panel.state.result
        dialog = self.start()
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "par.png")
            self.assertTrue(to_qimage(self.image[1:]).save(path))
            dialog.set_file(path)
            wait(self.win.worker, "dimensiones incompatibles")
            self.assertIsNone(dialog.data)
            self.assertIn("mismo ancho", dialog.status.text())
            self.assertFalse(dialog.promote.isEnabled())
            self.assertTrue(to_qimage(self.image).save(path))
            dialog.set_file(path)
            wait(self.win.worker, "segunda captura")
            self.assertIsNone(dialog.data.corner_error)
            self.assertEqual(dialog.data.comparison.final, 0)
            self.assertIs(panel.state.result, previous)
            expected = dialog.pair.reference
            dialog.promote.click()
        self.assertIsNone(self.win.registration)
        self.assertEqual(panel.state.steps, 1)
        self.assertFalse(panel.state.input.flags.writeable)
        self.assertIsNone(panel.state.result)
        np.testing.assert_array_equal(panel.state.input, expected)
        panel.reset_button.click()
        np.testing.assert_array_equal(panel.state.input, self.image)

    def test_cancel_replace_close_and_recover(self):
        self.win.experiment_button.click()
        self.win.registration_button.click()
        dialog = self.win.registration
        dialog.cancel.click()
        wait(self.win.worker, "cancelar")
        self.assertIsNone(dialog.data)
        dialog.run.click()
        dialog.tx.setValue(2.25)
        dialog.shear.setValue(1.0)
        dialog.sy.setValue(99)
        dialog.run.click()
        wait(self.win.worker, "reemplazar")
        self.assertLess(dialog.data.corner_error, 0.3)
        self.assertTrue(dialog.promote.isEnabled())
        dialog.run.click()
        dialog.cancel.click()
        self.assertFalse(dialog.promote.isEnabled())
        dialog.run.click()
        dialog.reject()
        self.win.generate("waves", 99, 88)
        wait(self.win.worker, "cerrar y cargar")
        self.assertIsNone(self.win.registration)
        self.assertEqual(self.win.session.original.shape, (88, 99, 3))

    def test_small_flat_and_cropped_inputs(self):
        self.win._loaded("Corta", self.image[:31])
        self.win.registration_button.click()
        self.assertIsNone(self.win.registration)
        self.assertIn("32", self.win.status.text())
        self.win._loaded("Plana", np.full((64, 64), 100, dtype=np.uint8))
        dialog = self.start()
        self.assertIsNone(dialog.data)
        self.assertIn("Rango", dialog.status.text())
        dialog.reject()
        self.win._loaded("Ancha", waves(521, 96))
        self.win.experiment_button.click()
        dialog = self.start()
        self.assertFalse(dialog.promote.isVisible())
        self.assertEqual(dialog.pair.reference.shape, (96, 512))
        self.assertIsNotNone(dialog.data)
        self.win.close()
        self.assertIsNone(self.win.registration)
