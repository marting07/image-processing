"""Integración del laboratorio 7B en el visor y el experimento."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from validation.reference import apply, select, wait


class SignalsWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.assertFalse(self.win.signals_button.isEnabled())

    def open_dialog(self):
        self.win.signals_button.click()
        self.app.processEvents()
        return self.win.signals

    def test_inspector_channel_row_and_column(self):
        image = waves(120, 48)
        self.win._loaded("Ondas", image)
        self.win.select_pixel(48, 17)
        self.win.show_mode("g")
        wait(self.win.worker, "verde")
        d = self.open_dialog()
        self.assertEqual(d.profile.channel.currentData(), "g")
        self.assertEqual(d.data.source.series[0], tuple(image[17, :, 1]))
        select(d.profile.axis, "column")
        self.assertEqual(d.data.source.series[0], tuple(image[:, 48, 1]))
        d.bottom.sampleSelected.emit(9)
        self.assertEqual((d.profile.x.value(), d.profile.y.value()), (48, 9))
        d.profile.canvas.pixelSelected.emit(20, 31)
        self.assertEqual(d.slider.value(), 31)
        self.assertEqual(d.data.source.series[0], tuple(image[:, 20, 1]))
        d.reject()
        self.assertIsNone(self.win.signals)
        self.assertEqual((self.win.session.x, self.win.session.y), (48, 17))
        self.assertEqual(self.win.session.mode, "g")

    def test_even_width_parity_and_last_pixel(self):
        self.win._loaded("Rampa", np.array([[0, 1, 2, 3, 4, 5]], np.uint8))
        self.win.select_pixel(5, 0)
        d = self.open_dialog()
        select(d.profile.method, "parity")
        self.assertEqual(d.data.source.series[0], (1, 2, 3, 4, 5))
        self.assertEqual(d.data.result.series, ((3, 3, 3, 3, 3), (-2, -1, 0, 1, 2)))
        self.assertEqual(d.slider.value(), 4)
        d.slider.setValue(2)
        self.assertEqual(d.profile.x.value(), 3)
        select(d.profile.axis, "column")
        self.assertEqual(d.data.result.series, ((3,), (0,)))
        self.assertEqual(d.profile.channel.count(), 1)

    def test_large_profile_stays_bounded_and_tracks_window(self):
        image = np.zeros((1, 4096), np.uint8)
        image[0, -1] = 240
        self.win._loaded("Extremo", image)
        d = self.open_dialog()
        d.profile.x.setValue(4095)
        select(d.profile.span, 2049)
        self.assertEqual(d.profile.start, 2047)
        self.assertEqual(d.data.source.series[0][-1], 240)
        d.top.sampleSelected.emit(0)
        self.assertEqual(d.profile.x.value(), 2047)
        self.assertEqual(d.profile.start, 2047)
        self.assertEqual(d.slider.value(), 0)

    def test_wave_controls_and_period(self):
        self.win._loaded("Ondas", waves(48, 32))
        d = self.open_dialog()
        select(d.mode, "wave")
        select(d.wave.interval, 25)
        d.wave.frequency.setValue(2)
        d.wave.amplitude.setValue(3)
        select(d.wave.phase, -1)
        d.top.sampleSelected.emit(25 * d.data.stride + 1)
        self.assertEqual(d.slider.value(), 25)
        self.assertAlmostEqual(d.data.result.series[0][25], 3)
        select(d.wave.kind, "period")
        for ms, n in ((100, 100), (200, 50), (300, 100)):
            select(d.wave.interval, ms)
            self.assertEqual(d.slider.value(), n)
            self.assertEqual(len(d.data.result.axis), 2 * n + 1)
            self.assertIn(f"{n} muestras", d.detail.text())
        select(d.wave.kind, "step")
        self.assertEqual(d.data.result.series[1][20], 1)

    def test_systems_and_causality(self):
        self.win._loaded("Ondas", waves(48, 32))
        d = self.open_dialog()
        select(d.mode, "system")
        for i in range(d.system.case.count()):
            d.system.case.setCurrentIndex(i)
            self.assertTrue(d.data.result.series)
        for key, expected in (("delay", (2, 2)), ("advance", (4, 7))):
            select(d.system.case, key)
            self.assertEqual(d.slider.value(), 6)
            self.assertEqual(tuple(trace[6] for trace in d.data.source.series), (3, 3))
            self.assertEqual(tuple(trace[6] for trace in d.data.result.series), expected)
        select(d.system.case, "stability")
        d.system.length.setValue(32)
        self.assertEqual(tuple(v[-1] for v in d.data.result.series), (3, 32))

    def test_active_input_is_read_only_and_result_survives(self):
        image = np.array([[3, 5, 7]], np.uint8)
        self.win._loaded("Gris", image.copy())
        self.win.experiment_button.click()
        panel = self.win.experiment
        panel.delta.setValue(10)
        apply(panel)
        panel.promote_button.click()
        panel.delta.setValue(20)
        previous = apply(panel)
        d = self.open_dialog()
        self.assertEqual(d.data.source.series, ((13, 15, 17),))
        d.reject()
        self.assertIs(panel.state.result, previous)
        self.assertEqual(panel.state.steps, 1)
        np.testing.assert_array_equal(self.win.session.original, image)
