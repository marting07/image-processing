"""Controles sintéticos del emparejamiento por bloques."""

from concurrent.futures import CancelledError
from unittest import TestCase

import numpy as np

from image_processing.operations.disparity import costs_at, match


def direct(left, right, x, y, size, maximum, metric, reverse=False):
    """Referencia sin sumas deslizantes, centrada en cualquiera de los planos."""
    h, w = left.shape
    r = size // 2
    candidates = []
    for d in range(maximum + 1):
        xl, xr = (x + d, x) if reverse else (x, x - d)
        if xr < r or xl >= w - r or not r <= y < h - r:
            break
        value = 0
        for j in range(y - r, y + r + 1):
            for i in range(-r, r + 1):
                value += abs(int(left[j, xl + i]) - int(right[j, xr + i])) ** (
                    1 if metric == "sad" else 2
                )
        candidates.append(value)
    best = min(candidates, default=-1)
    if len(candidates) < 2:
        return candidates, best, -1, 1
    if candidates.count(best) > 1:
        return candidates, best, -1, 2
    return candidates, best, candidates.index(best), 0


class DisparityTests(TestCase):
    def test_against_direct_search_in_both_directions(self):
        left = np.array([[(x * y + x * x + y) % 7 for x in range(12)]
                         for y in range(8)], dtype=np.uint8)
        right = left[::-1, ::-1]
        left.flags.writeable = False
        for metric in ("sad", "ssd"):
            for size in (3, 5):
                options = dict(size=size, maximum=4, metric=metric)
                m = match(left, right, **options)
                for plane, dtype in ((m.cost, np.int64), (m.disparity, np.int16),
                                     (m.reverse, np.int16), (m.status, np.uint8)):
                    self.assertEqual(plane.shape, left.shape)
                    self.assertEqual(plane.dtype, dtype)
                for y in range(8):
                    for x in range(12):
                        args = left, right, x, y
                        values, best, d, status = direct(*args, **options)
                        rev = direct(*args, **options, reverse=True)[2]
                        if status == 0:
                            back = direct(left, right, x - d, y, **options, reverse=True)[2]
                            if back != d:
                                d, status = -1, 3
                        self.assertEqual(costs_at(*args, **options),
                                         tuple(values + [None] * (5 - len(values))))
                        self.assertEqual((m.cost[y, x], m.disparity[y, x],
                                          m.reverse[y, x], m.status[y, x]),
                                         (best, d, rev, status))

    def test_zero_and_insufficient_support(self):
        a = np.array([[0, 1, 2, 3, 4]] * 3, dtype=np.uint8)
        m = match(a, a, size=3, maximum=1)
        self.assertEqual(list(m.disparity[1]), [-1, -1, 0, -1, -1])
        self.assertEqual(list(m.status[1]), [1, 1, 0, 3, 1])
        self.assertEqual(list(m.cost[1]), [-1, 0, 0, 0, -1])

    def test_unique_minimum_rejected_by_reverse_search(self):
        a = np.array([[0, 1, 2, 3, 4, 5]] * 3, dtype=np.uint8)
        b = np.array([[0, 1, 2, 5, 6, 7]] * 3, dtype=np.uint8)
        m = match(a, b, size=3, maximum=1)
        self.assertEqual(m.reverse[1, 3], 1)
        self.assertEqual(m.status[1, 3], 3)
        self.assertEqual(m.disparity[1, 3], -1)

    def test_shift_at_maximum(self):
        a = np.array([[0, 1, 2, 3, 4, 5, 6]] * 3, dtype=np.uint8)
        b = a.copy()
        b[:, :-2] = a[:, 2:]
        m = match(a, b, size=3, maximum=2)
        self.assertEqual(list(m.disparity[1, 3:6]), [2, 2, 2])
        self.assertEqual(list(m.reverse[1, 1:4]), [2, 2, 2])

    def test_ties_and_large_costs(self):
        a = np.zeros((15, 79), dtype=np.uint8)
        b = np.full_like(a, 255)
        for metric, value in (("sad", 255), ("ssd", 65025)):
            m = match(a, b, size=15, maximum=64, metric=metric)
            self.assertEqual(m.cost[7, 71], 225 * value)
            self.assertEqual(m.status[7, 71], 2)
            self.assertEqual(m.disparity[7, 71], -1)
            self.assertEqual(m.reverse[7, 7], -1)

    def test_invalid_parameters_and_images(self):
        a = np.zeros((16, 80), dtype=np.uint8)
        for opts in (dict(size=2), dict(size=4), dict(size=17), dict(size=3.0),
                     dict(maximum=0), dict(maximum=True), dict(maximum=65),
                     dict(metric="other")):
            with self.assertRaises(ValueError):
                match(a, a, **opts)
        for invalid in (a[:5], a[:, :22], np.zeros((16, 80, 3), dtype=np.uint8),
                        np.zeros((513, 80), dtype=np.uint8), np.zeros((16, 513), dtype=np.uint8)):
            with self.assertRaises(ValueError):
                match(invalid, invalid)
        with self.assertRaises(ValueError):
            match(a, a[:-1])
        with self.assertRaises(TypeError):
            match(a, a.astype(np.int16))
        with self.assertRaises(ValueError):
            costs_at(a, a, 80, 0)

    def test_cancel_during_matching(self):
        a = np.zeros((16, 80), dtype=np.uint8)
        checks = iter([False] * 9 + [True])
        with self.assertRaises(CancelledError):
            match(a, a, cancelled=lambda: next(checks))
