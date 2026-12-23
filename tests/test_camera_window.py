"""Escenas de calibración y recorrido del visor de cámara en la ventana real."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from image_processing.adapters.waves import waves
from image_processing.app.window import MainWindow
from image_processing.lab.camera_study import (
    calibrate, model_view, point_count, reserved_indices,
)
from validation.reference import select


class CameraStudyTests(unittest.TestCase):
    def test_model_links_focal_distance_and_disparity(self):
        near, far = model_view(7, 3500, 0, 60), model_view(7, 7000, 0, 60)
        self.assertEqual(len(near.edges), 12)
        self.assertAlmostEqual(near.disparity, 12, delta=1e-9)
        self.assertAlmostEqual(far.disparity, 6, delta=1e-9)
        for a, b in zip(near.principal, (319.5, 239.5)):
            self.assertAlmostEqual(a, b, delta=1e-9)
        # Sin giro, solo las aristas en Z convergen, en el punto principal.
        self.assertEqual(near.vanishing[:2], (None, None))
        self.assertAlmostEqual(near.vanishing[2][0], 319.5, delta=1e-9)
        with self.assertRaises(ValueError):
            model_view(7, 900, 0, 60)

    def test_exact_and_noisy_scenes(self):
        for scene in ("cube", "planes", "notes"):
            with self.subTest(scene=scene):
                data = calibrate(scene, 0, 2)
                self.assertEqual(sum(data.reserved), 2)
                self.assertLess(data.fit.rmse, 1e-6)
                self.assertLess(data.reserve_rmse, 1e-5)
        noisy = calibrate("cube", 0.5, 4)
        self.assertEqual(noisy.observed, calibrate("cube", 0.5, 4).observed)
        self.assertGreater(noisy.fit.rmse, 0.1)
        self.assertLess(noisy.reserve_rmse, 2)
        self.assertEqual(noisy.fit.behind, 0)
        self.assertIsNone(calibrate("cube", 0, 0).reserve_rmse)

    def test_reserve_limits_and_degenerate_scene(self):
        self.assertEqual(reserved_indices(8, 2), (2, 6))
        self.assertEqual(len(set(reserved_indices(27, 21))), 21)
        self.assertEqual(point_count("notes"), 8)
        for bad in (-1, 3):
            with self.assertRaises(ValueError):
                reserved_indices(8, bad)
        with self.assertRaisesRegex(ValueError, "coplanares"):
            calibrate("flat", 0.5, 2)
        with self.assertRaises(ValueError):
            calibrate("otra", 0, 0)


class CameraWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.win = MainWindow()
        self.addCleanup(self.win.close)
        self.win.show()
        self.assertFalse(self.win.camera_button.isEnabled())
        self.win._loaded("Ondas", waves(96, 80))
        self.original = self.win.session.original.copy()
        self.win.camera_button.click()
        self.d = self.win.camera
        self.app.processEvents()

    def test_modes_errors_and_recovery(self):
        d = self.d
        self.assertIn("Disparidad d = fB/Z = 12 px", d.metrics.text())
        self.assertFalse(d.sample.isVisible())
        select(d.mode, "fit")
        self.assertIn("RMSE de reserva", d.metrics.text())
        select(d.scene, "notes")
        self.assertEqual((d.reserved.value(), d.reserved.maximum()), (2, 2))
        self.assertIsNotNone(d.data)
        select(d.scene, "flat")
        self.assertIsNone(d.data)
        self.assertIn("coplanares", d.status.text())
        self.assertEqual(d.view.observed, ())
        select(d.scene, "cube")
        self.assertIsNotNone(d.data)

    def test_click_selects_point_and_amplify_keeps_fit(self):
        d = self.d
        select(d.mode, "fit")
        data = d.data
        self.app.processEvents()
        target = d.view.to_widget(data.observed[5])
        QTest.mouseClick(d.view, Qt.MouseButton.LeftButton,
                         pos=QPoint(round(target.x()), round(target.y())))
        self.assertEqual(d.view.selected, 5)
        self.assertTrue(d.sample.text().startswith("Punto 6 ·"))
        d.amplify.click()
        self.assertEqual(d.view.magnify, 20)
        self.assertIs(d.data, data)

    def test_return_keeps_the_session(self):
        self.d.reject()
        self.app.processEvents()
        self.assertIsNone(self.win.camera)
        self.assertEqual(self.win.session.original.tobytes(), self.original.tobytes())


if __name__ == "__main__":
    unittest.main()
