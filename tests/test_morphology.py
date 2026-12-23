"""Máscaras de control del filtro binario de Calderón, apartado 7.10."""

from concurrent.futures import CancelledError
from unittest import TestCase

import numpy as np

from image_processing.operations.morphology import footprint, morphology


def mask(*rows):
    return np.array([[255 if c == "#" else 0 for c in row] for row in rows], dtype=np.uint8)


class MorphologyTests(TestCase):
    def test_centered_offsets_in_row_order(self):
        self.assertEqual(footprint("cross", 3), ((0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)))
        for size in (1, 3, 5, 7):
            for shape, count in (("square", size ** 2), ("cross", 2 * size - 1)):
                offsets = footprint(shape, size)
                self.assertEqual(len(set(offsets)), count)
                self.assertIn((0, 0), offsets)
                for dx, dy in offsets:
                    self.assertLessEqual(max(abs(dx), abs(dy)), size // 2)
                    if shape == "cross":
                        self.assertEqual(dx * dy, 0)

    def test_cross_dilates_point_and_erodes_without_testing_corners(self):
        point = mask(".....", "..#..", ".....")
        cross = mask("..#..", ".###.", "..#..")
        expanded = morphology(point, "dilation", "cross", 3)
        contracted = morphology(cross, "erosion", "cross", 3)
        self.assertIsNone(expanded.intermediate)
        self.assertIsNone(contracted.intermediate)
        np.testing.assert_array_equal(expanded.image, cross)
        np.testing.assert_array_equal(contracted.image, point)
        square = morphology(cross, "erosion", "square", 3)
        np.testing.assert_array_equal(square.image, mask(".....", ".....", "....."))

    def test_exterior_edge_has_white_magnitude_and_excludes_original(self):
        source = mask("....", "....", "...#")
        result = morphology(source, "edge", "square", 3)
        np.testing.assert_array_equal(result.intermediate, mask("....", "..##", "..##"))
        np.testing.assert_array_equal(result.image, mask("....", "..##", "..#."))
        self.assertEqual(result.image.dtype, np.uint8)
        self.assertEqual(result.intermediate.dtype, np.uint8)

    def test_opening_removes_isolated_point_and_recovers_square(self):
        source = mask("......", ".###..", ".###.#", ".###..", "......")
        result = morphology(source, "opening", "square", 3)
        np.testing.assert_array_equal(
            result.intermediate, mask("......", "......", "..#...", "......", "......")
        )
        np.testing.assert_array_equal(
            result.image, mask("......", ".###..", ".###..", ".###..", "......")
        )

    def test_closing_fills_hole_and_extends_intermediate_with_zero(self):
        source = mask("#####", "#####", "##.##", "#####", "#####")
        result = morphology(source, "closing", "square", 3)
        np.testing.assert_array_equal(result.intermediate, mask(*(["#####"] * 5)))
        np.testing.assert_array_equal(
            result.image, mask(".....", ".###.", ".###.", ".###.", ".....")
        )

    def test_unit_element_on_read_only_view_produces_independent_arrays(self):
        source = mask("#..#.", "...##")[:, ::-1]
        source.flags.writeable = False
        for op in ("dilation", "erosion", "opening", "closing", "edge"):
            result = morphology(source, op, "cross", 1)
            expected = mask(".....", ".....") if op == "edge" else source
            np.testing.assert_array_equal(result.image, expected)
            result.image[0, 0] = 255
            if result.intermediate is not None:
                np.testing.assert_array_equal(result.intermediate, source)
                result.intermediate[0, 0] = 255
            self.assertEqual(source[0, 0], 0)

    def test_large_element_on_single_pixel(self):
        for shape in ("cross", "square"):
            for operation, expected in (("erosion", "."), ("dilation", "#")):
                result = morphology(mask("#"), operation, shape, 7)
                np.testing.assert_array_equal(result.image, mask(expected))

    def test_strict_binary_plane_even_when_or_would_short_circuit(self):
        for source in ([[0]], np.array([[255]]), np.array([[True]])):
            with self.assertRaises(TypeError):
                morphology(source, "dilation", "square", 3)
        for source in (np.empty((0, 1), dtype=np.uint8), np.zeros((1, 1, 3), dtype=np.uint8),
                       np.array([[255, 1]], dtype=np.uint8), np.array([[254]], dtype=np.uint8)):
            with self.assertRaises(ValueError):
                morphology(source, "dilation", "square", 3)

    def test_invalid_parameters(self):
        for shape, size in (("square", True), ("cross", 3.0), (None, 3)):
            with self.assertRaises(TypeError):
                footprint(shape, size)
        for shape, size in (("circle", 3), ("square", 2), ("cross", 9), ("cross", -1)):
            with self.assertRaises(ValueError):
                footprint(shape, size)
        for operation, error in ((None, TypeError), ("gradient", ValueError)):
            with self.assertRaises(error):
                morphology(mask("."), operation, "cross", 1)

    def test_cancel_during_validation_first_and_second_passes(self):
        source = np.zeros((1, 513), dtype=np.uint8)
        for operation in ("opening", "closing", "edge"):
            for stop in (1, 3, 5):
                signals = iter([False] * stop + [True])
                with self.assertRaises(CancelledError):
                    morphology(source, operation, "square", 3, cancelled=lambda: next(signals))
