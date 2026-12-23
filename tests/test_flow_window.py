"""Flujo de dos fotogramas, inspector y cadena de experimentos."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QPushButton

from image_processing.adapters.images import to_qimage
from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.flow import Options, analyze
from image_processing.lab.registration import prepare
from image_processing.operations.matrix import affine
from validation.checks import wait


class FlowAnalysisTests(unittest.TestCase):
    def test_known_motion_only_affects_evaluation(self):
        image = waves(96, 80)
        pair = prepare(image, truth=affine(96, 80, tx=4, ty=-3))
        a = analyze(pair, Options())
        b = analyze(prepare(image, moving=pair.moving), Options())
        self.assertEqual(a.vectors, b.vectors)
        self.assertEqual(a.valid, a.evaluated)
        self.assertGreater(a.valid, 12)
        self.assertLess(a.mean_error, 0.01)
        self.assertAlmostEqual(a.mean_speed, 5, places=2)
        self.assertIsNone(b.expected)
        self.assertIsNone(b.mean_error)
        self.assertEqual(b.evaluated, 0)

    def test_outside_destinations_do_not_count_as_zero_error(self):
        pair = prepare(waves(96, 80), truth=affine(96, 80, tx=25))
        data = analyze(pair, Options())
        outside = [p for p in data.expected if p.status == "border"]
        self.assertEqual(len(outside), 5)
        self.assertEqual(data.evaluated, sum(p.status == "ok" and p.x + 25 < 96
                                            for p in data.vectors))


class FlowWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.assertFalse(self.win.flow_button.isEnabled())
        self.source = waves(96, 80)
        self.win._loaded("Prueba", self.source)

    def open(self):
        self.win.flow_button.click()
        wait(self.win.worker, "flujo óptico")
        return self.win.flow

    def test_toolbar_fits_and_shortcuts_are_unique(self):
        bar = self.win.flow_button.parentWidget()
        buttons = bar.findChildren(QPushButton)
        shortcuts = [b.shortcut().toString() for b in buttons if not b.shortcut().isEmpty()]
        self.assertEqual(len(shortcuts), len(set(shortcuts)))
        style = self.win.styleSheet()
        # El ancho del texto depende de la tipografía del sistema.
        for size in (12, 13, 15):
            self.win.setStyleSheet(f"{style}\n#top QPushButton {{ font-size:{size}px; }}")
            for width in (1600, 1400, 1220, 1160, 1060, 920, 1060, 1600):
                with self.subTest(size=size, width=width):
                    self.win.resize(width, 700)
                    self.app.processEvents()
                    self.assertGreaterEqual(self.win.width(), width)
                    self.assertLessEqual(bar.layout().minimumSize().width(), self.win.width())
                    self.assertEqual([b.shortcut().toString() for b in buttons
                                      if not b.shortcut().isEmpty()], shortcuts)
            self.assertTrue(self.win.brand.isVisible())

    def test_view_controls_selection_and_matrix(self):
        p = self.open()
        self.assertFalse(p.promote.isVisible())
        data = p.data
        p.canvas.pixelSelected.emit(33, 39)
        self.assertEqual((p.x, p.y), (32, 40))
        p.second.pixelSelected.emit(51, 38)
        self.assertEqual((p.x, p.y), (48, 40))
        self.assertIn("Simulado", p.sample.text())
        p.background.click()
        p.rejected.click()
        p.scale.setValue(4)
        p.truth.click()
        self.assertIs(p.data, data)
        self.assertIn("conocido", p.field_title.text())
        readings = []

        def inspect():
            detail = self.app.activeModalWidget()
            readings.append(detail.table.rowCount())
            detail.table.setCurrentCell(readings[0] - 1, 0)
            readings.append(detail.system.text())
            detail.reject()

        QTimer.singleShot(50, inspect)
        p.detail.click()
        self.assertEqual(readings[0], len(p.selected.history))
        last = p.selected.history[-1]
        self.assertIn(f"{last.bx:.7g}", readings[1])
        self.assertIn(f"{p.selected.u:+.5f}", readings[1])
        pair = p.pair
        p.step.setValue(32)
        self.assertIsNone(p.selected)
        self.assertFalse(p.truth.isChecked())
        self.assertFalse(p.detail.isEnabled())
        p.run.click()
        wait(self.win.worker, "otra rejilla")
        self.assertIs(p.pair, pair)
        self.assertLess(len(p.data.vectors), len(data.vectors))

    def test_external_frame_and_return_to_simulation(self):
        p = self.open()
        moving, original = p.pair.moving, p.data
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "segundo.png")
            self.assertTrue(to_qimage(moving[1:]).save(path))
            p.set_file(path)
            wait(self.win.worker, "dimensiones")
            self.assertIn("mismo ancho", p.status.text())
            self.assertIsNone(p.data)
            self.assertTrue(to_qimage(moving).save(path))
            p.set_file(path)
            wait(self.win.worker, "segundo fotograma")
            self.assertEqual(p.data.vectors, original.vectors)
            self.assertFalse(p.truth.isVisible())
            self.assertNotIn("EPE", p.metrics.text())
            p.reset.click()
            wait(self.win.worker, "simulación")
            self.assertEqual(p.data, original)

    def test_explicit_chain_only_promotes_second_frame(self):
        self.win.experiment_button.click()
        panel = self.win.experiment
        panel.apply_button.click()
        wait(self.win.worker, "brillo")
        old = panel.state.result
        self.open().reject()
        self.assertIs(panel.state.result, old)
        p = self.open()
        p.rejected.click()
        output = p.pair.moving.copy()
        p.promote.click()
        self.assertIsNone(self.win.flow)
        self.assertEqual(panel.state.steps, 1)
        np.testing.assert_array_equal(panel.state.input, output)
        self.assertFalse(panel.state.input.flags.writeable)
        panel.reset_button.click()
        np.testing.assert_array_equal(panel.state.input, self.source)

    def test_cancel_replace_and_close(self):
        self.win.flow_button.click()
        p = self.win.flow
        p.cancel.click()
        wait(self.win.worker, "cancelación")
        self.assertIsNone(p.data)
        p.run.click()
        p.tx.setValue(4)
        self.assertIsNone(p.pair)
        p.run.click()
        wait(self.win.worker, "reemplazo")
        self.assertAlmostEqual(p.selected.u, 4, delta=0.1)
        p.run.click()
        p.reject()
        self.win.generate("waves", 88, 76)
        wait(self.win.worker, "otra entrada")
        self.assertIsNone(self.win.flow)
        self.assertEqual(self.win.session.original.shape, (76, 88, 3))

    def test_flat_and_cropped_images(self):
        self.win.experiment_button.click()
        self.win._loaded("Negra", np.zeros((64, 64), dtype=np.uint8))
        p = self.open()
        self.assertEqual(p.data.valid, 0)
        self.assertIsNone(p.data.mean_speed)
        self.assertIsNone(p.data.mean_error)
        self.assertFalse(p.promote.isEnabled())
        p.second.pixelSelected.emit(12, 8)
        self.assertEqual((p.x, p.y), (32, 32))
        self.assertIn("Textura", p.sample.text())
        p.reject()
        self.win._loaded("Ancha", waves(521, 64))
        p = self.open()
        self.assertEqual(p.pair.reference.shape, (64, 512))
        self.assertFalse(p.promote.isVisible())
