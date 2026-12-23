"""La selección se comparte y solo se promueven resultados completos y vigentes."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.checks import wait
from validation.reference import select


class LocalFiltersWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.worker = self.win.worker

    def open(self, experiment=False, width=64):
        self.assertFalse(self.win.filters_button.isEnabled())
        self.win._loaded("Ondas", waves(width, 64))
        if experiment:
            self.win.experiment_button.click()
        self.win.filters_button.click()
        wait(self.worker, "mediana")
        return self.win.filters

    def test_compact_toolbar_preserves_shortcut(self):
        shortcut = self.win.pattern_button.shortcut()
        self.assertFalse(shortcut.isEmpty())
        for width, text in ((920, "Patrón"), (1160, "Generar patrón")):
            self.win.resize(width, 700)
            self.app.processEvents()
            self.assertEqual(self.win.pattern_button.text(), text)
            self.assertEqual(self.win.pattern_button.shortcut(), shortcut)

    def test_selected_window_and_noise(self):
        d = self.open()
        self.assertFalse(d.can_chain)
        d.frames[3].pixelSelected.emit(0, 0)
        self.assertIn("4 valores", d.detail.text())
        self.assertIn(f"[{d.data.median[0, 0]}]", d.detail.text())
        self.assertEqual(d.cells[16].text(), "—")
        d.frames[1].zoom_in()
        self.assertEqual(d.frames[1].zoom_factor, d.frames[2].zoom_factor)
        prev = d.data.noisy.copy()
        d.seed.setValue(80)
        wait(self.worker, "otro sorteo")
        self.assertFalse(np.array_equal(d.data.noisy, prev))
        d.seed.setValue(79)
        select(d.size, 5)
        wait(self.worker, "cambio de ventana")
        np.testing.assert_array_equal(d.data.noisy, prev)
        self.assertEqual(d.pixel, (0, 0))

    def test_binary_edge_and_chain(self):
        d = self.open(True)
        before = self.win.session.original.copy()
        select(d.mode, "binary")
        select(d.shape, "cross")
        select(d.channel, "b")
        select(d.operation, "edge")
        wait(self.worker, "borde")
        np.testing.assert_array_equal(d.data.plane, before[:, :, 2])
        y, x = next((y, x) for y, x in np.ndindex(d.data.result.shape) if d.data.result[y, x])
        d.frames[2].pixelSelected.emit(x, y)
        self.assertIn("-255", d.detail.text())
        self.assertEqual(d.cells[16].text(), "·")
        expected = d.data.result.copy()
        d.promote.click()
        wait(self.worker, "encadenar")
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)
        np.testing.assert_array_equal(self.win.session.original, before)
        self.win.filters_button.click()
        wait(self.worker, "entrada binaria")
        self.assertEqual(self.win.filters.channel.count(), 1)
        np.testing.assert_array_equal(self.win.filters.data.plane, expected)

    def test_cancel_and_promote_mean(self):
        d = self.open(True)
        d.percent.setValue(10)
        self.assertFalse(d.promote.isEnabled())
        d.cancel.click()
        wait(self.worker, "descarte")
        self.assertIsNone(d.data)
        d.retry.click()
        wait(self.worker, "reintento")
        select(d.output, "mean")
        expected = d.data.mean_view.copy()
        d.promote.click()
        wait(self.worker, "media")
        np.testing.assert_array_equal(self.win.experiment.state.input, expected)

    def test_cropped_input_and_error(self):
        d = self.open(True, 518)
        before = self.win.experiment.state.input.copy()
        self.assertFalse(d.promote.isEnabled())
        self.assertEqual(d.image.shape, (64, 512, 3))
        np.testing.assert_array_equal(d.image, before[:, 3:515])
        select(d.mode, "binary")
        self.win._error("simulado")
        self.assertIsNone(d.data)
        self.assertIn("simulado", d.summary.text())
        d.retry.click()
        d.reject()
        wait(self.worker, "salida")
        self.assertIsNone(self.win.filters)
        np.testing.assert_array_equal(self.win.experiment.state.input, before)
