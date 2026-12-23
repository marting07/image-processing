"""Regiones conectadas y coincidencia de máscaras con casos pequeños."""

from concurrent.futures import CancelledError
from random import Random
from unittest import TestCase

import numpy as np

from image_processing.operations.components import Region, connected_components, keep_large
from image_processing.operations.overlap import overlap


def mask(*rows):
    return np.array([[255 if c == "#" else 0 for c in row] for row in rows], dtype=np.uint8)


def flood(source, connectivity):
    """Referencia independiente por inundación, numerada con el mismo orden."""
    height, width = source.shape
    labels = np.zeros(source.shape, dtype=np.int32)
    steps = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
             if (dx or dy) and (connectivity == 8 or not dx or not dy)]
    count = 0
    for y in range(height):
        for x in range(width):
            if not source[y, x] or labels[y, x]:
                continue
            count += 1
            labels[y, x] = count
            pending = [(x, y)]
            while pending:
                i, j = pending.pop()
                for dx, dy in steps:
                    a, b = i + dx, j + dy
                    if 0 <= a < width and 0 <= b < height and source[b, a] and not labels[b, a]:
                        labels[b, a] = count
                        pending.append((a, b))
    return labels


class ComponentsTests(TestCase):
    def test_corner_contact_depends_on_connectivity(self):
        source = mask("##..", "##..", "..##")
        eight = connected_components(source, 8)
        self.assertEqual(eight.regions, (Region(1, 6, 0, 0, 3, 2, 7 / 6, 1.0),))
        four = connected_components(source, 4)
        np.testing.assert_array_equal(four.labels, [[1, 1, 0, 0], [1, 1, 0, 0], [0, 0, 2, 2]])
        self.assertEqual(four.regions, (Region(1, 4, 0, 0, 1, 1, .5, .5),
                                        Region(2, 2, 2, 2, 3, 2, 2.5, 2.0)))

    def test_late_union_joins_provisional_labels(self):
        # Las dos ramas solo se encuentran en la última fila.
        source = mask("#.#.#", "#.#.#", "#.###", "###..")
        for connectivity in (4, 8):
            result = connected_components(source, connectivity)
            self.assertEqual(len(result.regions), 1)
            np.testing.assert_array_equal(result.labels, source // 255)

    def test_matches_flood_fill(self):
        for seed in range(8):
            rng = Random(seed)
            source = np.array([[255 * (rng.random() < .55) for _ in range(31)] for _ in range(23)],
                              dtype=np.uint8)
            for connectivity in (4, 8):
                result = connected_components(source, connectivity)
                np.testing.assert_array_equal(result.labels, flood(source, connectivity))
                self.assertEqual(sum(r.area for r in result.regions), np.count_nonzero(source))

    def test_empty_full_and_read_only_view(self):
        self.assertEqual(connected_components(mask("..", ".."), 4).regions, ())
        source = mask("###", "###")[:, ::-1]
        source.flags.writeable = False
        self.assertEqual(connected_components(source, 4).regions, (Region(1, 6, 0, 0, 2, 1, 1.0, .5),))

    def test_area_filter_is_inclusive_and_renumbers(self):
        found = connected_components(mask("#.##.###"), 4)
        kept = keep_large(found, 2)
        np.testing.assert_array_equal(kept.labels, [[0, 0, 1, 1, 0, 2, 2, 2]])
        self.assertEqual([(r.label, r.area) for r in kept.regions], [(1, 2), (2, 3)])
        self.assertEqual(found.labels[0, 0], 1)
        self.assertEqual(keep_large(found, 4).regions, ())

    def test_invalid_input_and_cancellation(self):
        with self.assertRaises(ValueError):
            connected_components(np.array([[0, 7]], dtype=np.uint8), 4)
        with self.assertRaises(ValueError):
            connected_components(np.zeros((2, 2, 3), dtype=np.uint8), 4)
        with self.assertRaises(ValueError):
            connected_components(mask("#"), 6)
        with self.assertRaises(TypeError):
            connected_components(mask("#"), 4.0)
        found = connected_components(mask("#"), 4)
        with self.assertRaises(ValueError):
            keep_large(found, 0)
        with self.assertRaises(TypeError):
            keep_large(found, True)
        wide = np.zeros((1, 513), dtype=np.uint8)
        for stop in (0, 1, 3):
            signals = iter([False] * stop + [True])
            with self.assertRaises(CancelledError):
                connected_components(wide, 4, cancelled=lambda: next(signals))
        with self.assertRaises(CancelledError):
            keep_large(found, 1, cancelled=lambda: True)


class OverlapTests(TestCase):
    def test_intersection_over_union(self):
        result = overlap(mask("###."), mask(".###"))
        self.assertEqual(result, (2, 1, 1, .5))
        self.assertEqual(overlap(mask("#."), mask(".#")).iou, 0)
        self.assertEqual(overlap(mask("#."), mask("#.")).iou, 1)
        self.assertIsNone(overlap(mask(".."), mask("..")).iou)

    def test_rejects_other_sizes_levels_and_cancels(self):
        with self.assertRaises(ValueError):
            overlap(mask("#"), mask("##"))
        with self.assertRaises(ValueError):
            overlap(np.array([[9]], dtype=np.uint8), mask("#"))
        with self.assertRaises(CancelledError):
            overlap(mask("#"), mask("#"), cancelled=lambda: True)
