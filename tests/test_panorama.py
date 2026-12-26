"""Emparejamiento de puntos, consenso, mezcla y panorámica completa."""

from concurrent.futures import CancelledError
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PyQt6.QtGui import QImageIOHandler, QImageWriter

from image_processing.adapters.images import read_image, to_qimage, upright
from image_processing.adapters.photos import read_photos, reduce
from image_processing.lab import panorama as lab
from image_processing.operations.homography import estimate_homography
from image_processing.operations.matrix import IDENTITY, inverse, multiply, project
from image_processing.operations.mosaic import (
    Layer, Patch, add_shifts, blend, chain, layout, overlap_gain, overlap_planes, render, shared,
    split, tent,
)
from image_processing.operations.parametric_registration import register
from image_processing.operations.point_matching import describe, match, normalize
from image_processing.operations.ransac import MAX_TRIALS, ransac, support, trials_needed


def shift(x, y):
    return (1.0, 0.0, x), (0.0, 1.0, y), IDENTITY[2]


class MatchingTests(unittest.TestCase):
    def test_patch_ignores_gain_and_offset(self):
        patch = normalize((10, 20, 30, 40))
        # Restar la media 25 deja (−15, −5, 5, 15), de norma √500.
        np.testing.assert_allclose(patch, np.array((-15, -5, 5, 15)) / 500 ** .5)
        np.testing.assert_allclose(patch, normalize((25, 45, 65, 85)))
        self.assertIsNone(normalize((7, 7, 7, 7)))

    def test_ratio_and_reciprocity(self):
        # Distancias 2 − 2ab. El primer punto tiene un solo candidato claro.
        a, b, c = (1.0, 0.0), (0.0, 1.0), (.8, .6)
        self.assertEqual(match((a,), (b, a)), ((0, 1, 0.0),))
        self.assertEqual(match((a,), (c, c)), ())
        # Los dos prefieren el mismo destino. Solo queda la pareja recíproca.
        self.assertEqual([(m.first, m.second) for m in match((c, a), (a, (0.0, -1.0)))], [(1, 0)])
        self.assertEqual(match((), (a,)), ())
        with self.assertRaises(ValueError):
            match((a,), (a,), 0)
        with self.assertRaises(CancelledError):
            match((a,), (a,), cancelled=lambda: True)

    def test_description_needs_the_whole_patch(self):
        plane = np.random.default_rng(1).integers(0, 256, (30, 40), dtype=np.uint8)
        points, codes = describe(plane, ((8, 15), (9, 9), (30, 20), (31, 20)))
        self.assertEqual(points, ((9, 9), (30, 20)))
        self.assertEqual(len(codes[0]), 49)
        self.assertEqual(describe(np.full((30, 40), 9, dtype=np.uint8), ((15, 15),)), ((), ()))


class RansacTests(unittest.TestCase):
    def test_trials_hand_example(self):
        # 0,5⁴ = 0,0625 y ln 0,01 / ln 0,9375 = 71,4.
        self.assertEqual(trials_needed(.5), 72)
        self.assertEqual((trials_needed(1), trials_needed(0)), (1, MAX_TRIALS))

    def test_false_pairs_are_rejected(self):
        truth = ((1.02, .03, 60), (-.02, .99, -4), (1e-4, 5e-5, 1))
        random = np.random.default_rng(3)
        source = [tuple(p) for p in random.uniform(0, 200, (60, 2)).tolist()]
        target = [project(truth, *p) for p in source]
        for i in range(24):
            target[i] = tuple(random.uniform(0, 200, 2).tolist())
        fit = ransac(source, target)
        self.assertTrue(set(range(24, 60)) <= set(fit.inliers))
        self.assertLess(len(fit.inliers), 39)
        for x, y in ((0, 0), (200, 200)):
            np.testing.assert_allclose(project(fit.matrix, x, y), project(truth, x, y), atol=.5)
        # Con todas las parejas el ajuste directo se desvía.
        direct = estimate_homography(source, target).matrix
        self.assertGreater(np.hypot(*np.subtract(project(direct, 0, 0), project(truth, 0, 0))), 5)
        self.assertEqual(fit, ransac(source, target))

    def test_degenerate_and_invalid(self):
        line = [(float(i), 2.0 * i) for i in range(6)]
        with self.assertRaises(ValueError):
            ransac(line, line)
        with self.assertRaises(ValueError):
            ransac(line[:3], line[:3])
        self.assertEqual(support(IDENTITY, [(0, 0), (5, 5)], [(3, 0), (5, 9)], 3), (0,))
        with self.assertRaises(CancelledError):
            ransac(line, line, cancelled=lambda: True)


class MosaicTests(unittest.TestCase):
    def test_chain_and_layout(self):
        # El punto x de una foto está en x − 6 de la siguiente.
        steps = shift(-6, 0), shift(-6, 1)
        matrices = chain(steps, 1)
        self.assertEqual([project(h, 0, 0) for h in matrices], [(-6, 0), (0, 0), (6, -1)])
        canvas = layout(steps, 1, (5, 10))
        self.assertEqual(canvas.shape, (6, 22))
        self.assertEqual(project(canvas.matrices[0], 0, 0), (0, 1))
        with self.assertRaises(ValueError):
            layout((((1, 0, 0), (0, 1, 0), (-.2, 0, 1)),), 1, (5, 10))

    def test_blend_and_gain_hand_example(self):
        self.assertEqual((tent(2, 1, 5, 3), tent(1, 1, 5, 3)), (1, .5))
        first, second = np.full((3, 5), 100, dtype=np.uint8), np.full((3, 5), 50, dtype=np.uint8)
        gain = overlap_gain(first, second, shift(-2, 0))
        self.assertEqual(gain, 2)
        layers = [render(first, IDENTITY, (3, 7)), render(second, shift(2, 0), (3, 7))]
        # En la columna 3 los pesos son 0,5 y 0,5, y la mezcla vale 75.
        self.assertEqual(blend(layers, (3, 7))[1].tolist()[2:5], [100, 75, 50])
        layers[1] = render(second, shift(2, 0), (3, 7), gain)
        self.assertTrue((blend(layers, (3, 7)) == 100).all())
        self.assertEqual(shared(*layers, (3, 7)), (2, 0, 4, 2))
        self.assertIsNone(shared(layers[0], Layer([], [], [0.0] * 21), (3, 7)))

    def test_outside_the_overlap_there_is_no_difference(self):
        layers = [Layer([], [5.0, 9.0, 0.0], [1.0, 1.0, 0.0]), Layer([], [0.0, 4.0, 7.0], [0.0, 1.0, 1.0])]
        first, second = overlap_planes(*layers, (1, 3), (0, 0, 2, 0))
        self.assertEqual((first.tolist(), second.tolist()), ([[5, 9, 7]], [[5, 4, 7]]))

    def test_symmetric_shift_hand_example(self):
        # I₁(x) = 10x e I₂(x) = 10(x − 4), así que w = 4. Con a = 1/4 se lee en q − 3 y en q + 1.
        self.assertEqual(split(1, 3), .25)
        layers = [Layer([], [], [1.0]), Layer([], [], [3.0])]
        before, after = [0.0, 0.0], [0.0, 0.0]
        add_shifts(*layers, Patch(0, 0, (1, 1), (4.0, 0.0)), (1, 1), before, after)
        self.assertEqual((before, after), ([-3, 0], [1, 0]))
        self.assertEqual(10 * (20 + before[0]), 10 * (20 + after[0] - 4))
        photo = np.array([[0, 10, 20, 30, 40]] * 2, dtype=np.uint8)
        moved = render(photo, IDENTITY, (2, 5), shifts=[1.0] * 10 + [0.0] * 10)
        self.assertEqual(moved.gray[:5], [10, 20, 30, 40, 0])
        self.assertEqual(moved.weights[4], 0)


class StartTests(unittest.TestCase):
    def test_registration_from_a_far_start(self):
        view = lab.mural()[40:140, :220, 1]
        first, second = view[:, :120].copy(), view[:, 80:200].copy()
        fit = register(first, second, "projective", levels=2, start=shift(-79, 1), share=.1)
        self.assertLess(np.hypot(*np.subtract(project(fit.matrix, 100, 50), (20, 50))), .02)
        with self.assertRaises(ValueError):
            register(first, second, "projective", start=shift(-79, 1))
        with self.assertRaises(ValueError):
            register(first, second, "projective", share=0)


class PhotoTests(unittest.TestCase):
    def test_orientation_and_reduction(self):
        kind = QImageIOHandler.Transformation
        image = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.uint8)
        self.assertEqual(upright(image, kind.TransformationRotate90).tolist(), [[4, 1], [5, 2], [6, 3]])
        self.assertEqual(upright(image, kind.TransformationRotate180).tolist(), [[6, 5, 4], [3, 2, 1]])
        self.assertEqual(upright(image, kind.TransformationRotate270).tolist(), [[3, 6], [2, 5], [1, 4]])
        block = np.array([[0, 10, 100, 100], [20, 30, 100, 100]], dtype=np.uint8)
        self.assertEqual(reduce(block, 2).tolist(), [[15, 100]])
        self.assertEqual(reduce(block, 9).tolist(), block.tolist())
        color = np.dstack((block, block, block))
        self.assertEqual(reduce(color, 2)[0].tolist(), [[15] * 3, [100] * 3])

    def test_files_follow_the_camera_orientation(self):
        image = np.zeros((40, 60), dtype=np.uint8)
        image[:, 30:] = 200
        with tempfile.TemporaryDirectory() as folder:
            paths = [str(Path(folder, f"{k}.jpg")) for k in range(2)]
            for path in paths:
                writer = QImageWriter(path)
                writer.setTransformation(QImageIOHandler.Transformation.TransformationRotate90)
                self.assertTrue(writer.write(to_qimage(image)))
            self.assertEqual(read_image(paths[0]).shape[:2], (60, 40))
            photos = read_photos(paths, 30)
            self.assertEqual(photos[0].shape[:2], (30, 20))
            self.assertLess(photos[0][3].max(), 20)
            self.assertGreater(photos[0][-3].min(), 180)
            with self.assertRaises(ValueError):
                read_photos(paths[:1], 30)
            to_qimage(image[:30].copy()).save(paths[1])
            with self.assertRaisesRegex(ValueError, "mismo ancho"):
                read_photos(paths, 30)


class PanoramaTests(unittest.TestCase):
    def test_camera_and_ripple_are_inverted(self):
        views, _ = lab.cameras((256, 512), 3, .5, 2, 2.0)
        for view in views:
            np.testing.assert_allclose(view.photo(*view.scene(40, 70)), (40, 70), atol=1e-6)
        # Una cámara que solo gira se describe con una homografía entre fotos.
        still = [v._replace(amplitude=0) for v in views]
        h = multiply(inverse(still[1].matrix), still[0].matrix)
        np.testing.assert_allclose(project(h, 40, 70), still[1].photo(*still[0].scene(40, 70)))

    def test_both_methods_on_known_photos(self):
        fields = [lab.prepare(None, "figures", (), 2, .5, 1, .1, amplitude, 0, .8, 3.0)
                  for amplitude in (0, 1.0)]
        rigid, wavy = (lab.detect(field, 4).estimates for field in fields)
        self.assertLess(rigid["projective"].mean, .05)
        self.assertLess(rigid["projective"].mean, rigid["points"].mean)
        self.assertGreater(wavy["projective"].mean, .7)
        self.assertLess(wavy["deformable"].mean, .3)
        self.assertEqual(wavy["deformable"].folded, 0)
        self.assertAlmostEqual(fields[0].pairs[0].gain, 1 / .9, delta=.02)
        self.assertEqual(wavy["deformable"].panorama.shape[:2], wavy["projective"].layout.shape)

    def test_unrelated_photos_are_refused(self):
        random = np.random.default_rng(5)
        photos = tuple(random.integers(0, 256, (60, 80), dtype=np.uint8) for _ in range(2))
        settings = 3, .5, 0, 0, 0, 0, .8, 3.0
        with self.assertRaisesRegex(ValueError, "foto 1 con la 2"):
            lab.prepare(None, "frames", photos, *settings)
        with self.assertRaises(ValueError):
            lab.prepare(None, "other", photos, *settings)
        with self.assertRaisesRegex(ValueError, "pequeña"):
            lab.prepare(photos[0], "image", (), *settings)
        with self.assertRaises(CancelledError):
            lab.prepare(None, "frames", photos, *settings, cancelled=lambda: True)


if __name__ == "__main__":
    unittest.main()
