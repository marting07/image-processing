"""Red convolucional pequeña, sus gradientes y su respuesta a los desplazamientos."""

from concurrent.futures import CancelledError
from random import Random
import unittest

from image_processing.adapters.digits import read_digits
from image_processing.lab import digit_convolution as lab
from image_processing.lab.digit_recognition import prepare
from image_processing.operations.convolution_network import (
    FilterNetwork, descend, forward, gradient_gap, gradients, initial, responses, windows, zones,
)
from image_processing.operations.digit_grid import shift_grid


class FilterTests(unittest.TestCase):
    # Un filtro que resta el píxel izquierdo al central, y dos clases.
    network = FilterNetwork(((0, 0, 0, -1, 1, 0, 0, 0, 0, 0),), ((1, 0), (-1, 2)))
    area = zones(1, 4, 1, 4)

    def test_windows_by_hand(self):
        views = windows((1, 2, 3, 4), 2, 3)
        self.assertEqual(views[0], (0, 0, 0, 0, 1, 2, 0, 3, 4, 1))
        self.assertEqual(views[3], (1, 2, 0, 3, 4, 0, 0, 0, 0, 1))
        for values, width, side in (((1, 2, 3), 2, 3), ((1, 2), 2, 2)):
            with self.assertRaises(ValueError):
                windows(values, width, side)

    def test_zones_cover_every_pixel_once(self):
        self.assertEqual(zones(2, 4, 2, 2), ((0, 1, 4, 5), (2, 3, 6, 7)))
        self.assertEqual(sorted(sum(zones(8, 8, 2, 4), ())), list(range(64)))
        with self.assertRaises(ValueError):
            zones(8, 8, 2, 3)

    def test_hand_example(self):
        views = windows((0, 1, 1, 0), 4, 3)
        self.assertEqual(responses(self.network.filters[0], views), [0, 1, 0, -1])
        state = forward(self.network, views, self.area)
        self.assertEqual((state.pooled, state.winners, state.shares), ([1, 1], [1], [.5, .5]))
        outer, slopes = gradients(self.network, state, views, 0)
        self.assertEqual(outer, [-.5, .5])
        self.assertEqual(slopes, [[0, 0, 0, 0, -1, -1, 0, 0, 0, -1]])
        after, _ = descend(self.network, views, self.area, 0, .1)
        for row, expected in zip((after.filters[0][3:6], *after.output),
                                 ((-1, 1.1, .1), (1.05, .05), (-1.05, 1.95)), strict=True):
            for value, wanted in zip(row, expected, strict=True):
                self.assertAlmostEqual(value, wanted)
        self.assertAlmostEqual(forward(after, views, self.area).shares[0], .6964, places=4)

    def test_moving_the_drawing_moves_only_the_winner(self):
        moved = forward(self.network, windows((0, 0, 1, 1), 4, 3), self.area)
        self.assertEqual((moved.pooled, moved.winners), ([1, 1], [2]))

    def test_gradient_matches_finite_differences(self):
        source = Random(5)
        for wide in (2, 4):
            areas = zones(4, 4, 2, wide)
            network = initial(3, 3, len(areas), 4, source)
            # Una mitad en blanco comprueba también las zonas sin tinta.
            views = windows([source.random() for _ in range(8)] + [0.0] * 8, 4, 3)
            self.assertLess(gradient_gap(network, views, areas, 2), 1e-8)


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_digits()
        cls.settings = lab.Settings(300, 8, 8, False)
        cls.field = cls.prepared()
        cls.result = lab.detect(cls.field, cls.settings)

    @classmethod
    def prepared(cls, shift=0):
        return prepare(*cls.data, None, "gray", "figures", shift)

    def test_a_shift_barely_matters(self):
        trained, estimate = self.result
        self.assertLess(trained.gap, 1e-8)
        self.assertEqual(sum(len(r) for layer in trained.network for r in layer), 410)
        self.assertGreater(estimate.test, .8)
        moved = lab.detect(self.prepared(1), self.settings, trained)
        self.assertIs(moved.trained, trained)
        self.assertLess(abs(moved.estimate.test - estimate.test), .03)

    def test_same_answer_when_no_ink_is_lost(self):
        # La columna vacía de cada lado mantiene las mismas ventanas dentro de la imagen.
        values = tuple((0, 0, 9, 16, 5, 0, 0, 0) * 8)
        network, places = self.result.trained.network, lab.areas(8)
        original = forward(network, lab.entry(values), places)
        for columns in (-1, 1, 2):
            moved = forward(network, lab.entry(shift_grid(values, columns)), places)
            self.assertEqual(moved.pooled, original.pooled)

    def test_contributions_add_up_to_the_score(self):
        trained, values = self.result.trained, self.field.digits[0].values
        parts = lab.contributions(trained, values, 0)
        self.assertEqual(sorted(f for _, f in parts), list(range(8)))
        pooled = forward(trained.network, lab.entry(values), lab.areas(8)).pooled
        weights = trained.network.output[0]
        self.assertAlmostEqual(sum(v for v, _ in parts) + weights[-1],
                               sum(w * h for w, h in zip(weights, pooled)))
        found = lab.response_map(trained, values, 0)
        self.assertEqual(len(found), 64)
        self.assertAlmostEqual(max(found[:16]), pooled[0])

    def test_settings_and_cancellation(self):
        with self.assertRaises(ValueError):
            lab.learn(self.field, self.settings._replace(width=3))
        with self.assertRaises(CancelledError):
            lab.learn(self.field, self.settings, cancelled=lambda: True)


if __name__ == "__main__":
    unittest.main()
