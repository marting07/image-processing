"""Flujo de dos fotogramas, inspector y cadena de experimentos."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QPushButton

from image_processing.adapters.images import to_qimage
from image_processing.adapters.sequence import MAX_FRAMES, ordered, read_frames
from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.flow import Options, analyze, consecutive, simulate
from image_processing.lab.registration import prepare
from image_processing.operations.matrix import affine, multiply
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


class SequenceTests(unittest.TestCase):
    def test_natural_order(self):
        names = ["f10.png", "F2.png", "f1.png", "f2b.png", "7.png"]
        self.assertEqual(ordered(names), ("7.png", "f1.png", "F2.png", "f2b.png", "f10.png"))

    def test_same_motion_between_all_neighbors(self):
        image, motion = waves(96, 80), affine(96, 80, tx=2, ty=-1, angle=1)
        frames = simulate(image, motion, 4)
        pairs = consecutive(frames, motion)
        self.assertEqual(len(pairs), 3)
        np.testing.assert_array_equal(pairs[0].moving, prepare(image, truth=motion).moving)
        # El tercero equivale a aplicar M dos veces sobre el original.
        twice = prepare(image, truth=multiply(motion, motion)).moving
        np.testing.assert_array_equal(frames[2], twice)
        for a, b in zip(pairs, pairs[1:]):
            self.assertIs(a.moving, b.reference)
        # Una traslación separa la composición del error local que añade el giro.
        shift = affine(96, 80, tx=2, ty=-1)
        for pair in consecutive(simulate(image, shift, 4), shift):
            data = analyze(pair, Options())
            self.assertGreater(data.evaluated, 8)
            self.assertLess(data.mean_error, 0.05)
        with self.assertRaises(ValueError):
            simulate(image, motion, 1)

    def test_files_must_share_size_and_be_readable(self):
        with TemporaryDirectory() as tmp:
            a, b, bad = (str(Path(tmp) / name) for name in ("a.png", "b.png", "c.png"))
            to_qimage(waves(64, 48)).save(a)
            to_qimage(waves(48, 64)).save(b)
            Path(bad).write_bytes(b"no")
            self.assertEqual([f.shape for f in read_frames([a, a])], [(48, 64)] * 2)
            for paths, text in (([a, b], "b.png mide 48 × 64"), ([a, bad], "c.png"),
                                ([a], "entre 2"), ([a] * (MAX_FRAMES + 1), "entre 2")):
                with self.assertRaisesRegex(ValueError, text):
                    read_frames(paths)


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

    def test_toolbar_refits_when_only_the_font_changes(self):
        bar = self.win.flow_button.parentWidget().layout()
        style = self.win.styleSheet()
        self.win.resize(1600, 700)
        self.app.processEvents()
        self.assertTrue(self.win.section.isVisible())
        size = 13
        while bar.minimumSize().width() <= 1600 and self.win.section.isVisible():
            size += 1
            self.win.setStyleSheet(f"{style}\n#top QPushButton {{ font-size:{size}px; }}")
            self.app.processEvents()
        self.assertLessEqual(bar.minimumSize().width(), 1600)
        self.assertFalse(self.win.section.isVisible())
        self.assertEqual(self.win.width(), 1600)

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
            p.set_files([path])
            wait(self.win.worker, "dimensiones")
            self.assertIn("mismo ancho", p.status.text())
            self.assertIsNone(p.data)
            self.assertTrue(to_qimage(moving).save(path))
            p.set_files([path])
            wait(self.win.worker, "segundo fotograma")
            self.assertEqual(p.data.vectors, original.vectors)
            self.assertFalse(p.truth.isVisible())
            self.assertNotIn("EPE", p.metrics.text())
            p.reset.click()
            wait(self.win.worker, "simulación")
            self.assertEqual(p.data, original)

    def test_open_navigate_and_play_a_sequence(self):
        self.win.experiment_button.click()
        p = self.open()
        self.assertTrue(p.promote.isVisible())
        self.assertFalse(p.navigation.isVisible())
        frames = simulate(waves(112, 88), affine(112, 88, tx=2, ty=1), 4)
        with TemporaryDirectory() as tmp:
            paths = [str(Path(tmp) / f"toma{n}.png") for n in (1, 2, 9, 10)]
            for frame, path in zip(frames, paths):
                self.assertTrue(to_qimage(frame).save(path))
            p.set_files(paths[::-1])
            wait(self.win.worker, "secuencia")
        self.assertEqual(p.paths, tuple(paths))
        self.assertEqual(len(p.results), 3)
        self.assertTrue(p.navigation.isVisible())
        self.assertFalse(p.promote.isVisible())
        self.assertFalse(p.truth.isVisible())
        self.assertFalse(p.previous.isEnabled())
        for i, pair in enumerate(p.pairs):
            np.testing.assert_array_equal(pair.reference, frames[i])
            np.testing.assert_array_equal(pair.moving, frames[i + 1])
        self.assertAlmostEqual(p.selected.u, 2, delta=0.05)
        self.assertAlmostEqual(p.selected.v, 1, delta=0.05)
        p.canvas.pixelSelected.emit(56, 44)
        point = p.x, p.y
        p.canvas.zoom_in()
        zoom = p.canvas.zoom_factor
        p.next.click()
        self.assertEqual((p.index, p.slider.value()), (1, 1))
        self.assertIs(p.data, p.results[1])
        self.assertEqual((p.x, p.y), point)
        self.assertEqual(p.canvas.zoom_factor, zoom)
        self.assertIn("toma2.png", p.filename.text())
        self.assertIn("toma9.png", p.filename.text())
        p.slider.setValue(2)
        self.assertFalse(p.next.isEnabled())
        p.play.click()
        self.assertTrue(p.player.isActive())
        p._advance()
        self.assertEqual(p.index, 0)
        p._advance()
        self.assertEqual(p.index, 1)
        self.assertTrue(p.play.isChecked())
        p.next.click()
        self.assertFalse(p.player.isActive())
        p.step.setValue(24)
        self.assertEqual((p.results, p.index), ((), 0))
        p.reset.click()
        wait(self.win.worker, "simulación")
        self.assertEqual(p.pair.reference.shape, (80, 96))
        self.assertTrue(p.promote.isVisible())

    def test_simulated_sequence_and_partial_cancel(self):
        p = self.open()
        p.count.setValue(5)
        p.run.click()
        for _ in range(3000):
            if p.results and p.results[0] is not None:
                break
            QTest.qWait(5)
        p.cancel.click()
        done = sum(r is not None for r in p.results)
        self.assertTrue(1 <= done <= 4)
        self.assertIn(f"{done} de 4", p.status.text())
        self.assertIsNotNone(p.data)
        wait(self.win.worker, "cancelación")
        self.assertEqual(sum(r is not None for r in p.results), done)
        p.run.click()
        wait(self.win.worker, "secuencia simulada")
        self.assertTrue(all(r.mean_error is not None for r in p.results))
        self.assertTrue(p.truth.isEnabled())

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
