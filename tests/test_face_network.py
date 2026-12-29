"""Red que compara rostros por parejas y su práctica con dibujos."""

from concurrent.futures import CancelledError
from math import sqrt
from random import Random
import unittest

from image_processing.lab import face_network as lab
from image_processing.lab.face_identification import person_spreads
from image_processing.operations.perceptron import Network
from image_processing.operations.siamese import (
    contrast, gradient_gap, gradients, initial, moved, trace,
)


class NetworkTests(unittest.TestCase):
    def test_point_by_hand(self):
        # Las sumas son 3 y 4, así que la norma es 5.
        found = trace(Network((), ((3, 0, 0), (0, 2, 2))), (1, 1, 1))
        self.assertEqual((found.point, found.size), ([.6, .8], 5))
        # Con capa oculta la segunda neurona recibe −1 y ReLU la anula.
        found = trace(Network(((1, 0, 0), (0, -1, 0)), ((2, 5, 0),)), (1, 1, 1))
        self.assertEqual((found.hidden, found.point, found.size), ([1, 0, 1], [1], 2))
        self.assertEqual(trace(Network((), ((0, 0),)), (1, 1)).point, [0])

    def test_contrast_by_hand(self):
        # A está en 0 y en 0,6. B, en 1. El margen es 0,7.
        loss, slopes = contrast(((0,), (.6,), (1,)), (0, 0, 1), .7)
        # La pareja de A aporta 0,6²/2. De las otras dos solo la que dista 0,4 está en el margen.
        self.assertAlmostEqual(loss, .18 + .045)
        for found, known in zip(slopes, (-.6, .6 + .3, -.3)):
            self.assertAlmostEqual(found[0], known)
        self.assertEqual(contrast(((0,), (0,)), (0, 1), 1), (.5, [[0], [0]]))

    def test_gradients_match_finite_differences(self):
        source = Random(4)
        samples = [(*(source.gauss(0, 1) for _ in range(5)), 1.0) for _ in range(6)]
        people = (0, 0, 1, 1, 2, 2)
        for hidden in (0, 4):
            network = initial(5, hidden, 3, source)
            self.assertLess(gradient_gap(network, samples, people, 1.2), 1e-7)

    def test_steps_reduce_the_loss(self):
        source = Random(5)
        samples = [(*(source.gauss(who, 1) for _ in range(4)), 1.0) for who in (0, 0, 1, 1)]
        network, speed, losses = initial(4, 3, 2, source), None, []
        for _ in range(40):
            loss, slopes = gradients(network, samples, (0, 0, 1, 1), 1)
            network, speed = moved(network, speed, slopes, .05, .5)
            losses.append(loss)
        self.assertLess(losses[-1], losses[0] / 2)

    def test_momentum_by_hand(self):
        network, slopes = Network((), ((1.0,),)), Network([], [[2.0]])
        network, speed = moved(network, None, slopes, .1, .5)
        self.assertAlmostEqual(network.output[0][0], .8)
        network, speed = moved(network, speed, slopes, .1, .5)
        # La velocidad es 0,5 · 2 + 2 = 3.
        self.assertAlmostEqual(network.output[0][0], .5)
        self.assertEqual(speed.output, [[3]])
        with self.assertRaises(ValueError):
            initial(0, 0, 1, Random(1))


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = lab.prepare(lab.draw(48), lab.ERROR)
        cls.settings = lab.Settings(16, 0, 1.0)
        cls.result = lab.detect(cls.field, cls.settings, .01)

    def test_people_are_in_one_part_only(self):
        parts = [{p.person for p in photos} for photos in self.field[:3]]
        self.assertEqual([len(p) for p in parts], [16, 8, 24])
        self.assertEqual(len(set.union(*parts)), 48)

    def test_entry_by_hand(self):
        patch = [0.0] * 1024
        patch[0], patch[1], patch[2] = 2, 2, -4
        found = lab.entry(patch)
        # Las dos primeras celdas promedian 1 y −1.
        self.assertEqual(len(found), 257)
        self.assertAlmostEqual(found[0], sqrt(.5))
        self.assertAlmostEqual(found[1], -sqrt(.5))
        self.assertEqual((found[2], found[-1]), (0, 1))

    def test_network_learns_and_beats_the_plain_patch(self):
        trained, estimates = self.result.trained, self.result.estimates
        self.assertLess(trained.gap, 1e-6)
        self.assertEqual(len(trained.epochs), lab.EPOCHS)
        self.assertLess(trained.epochs[-1].training, trained.epochs[0].training)
        kept = trained.epochs[trained.best - 1].validation
        self.assertEqual(kept, min(e.validation for e in trained.epochs))
        self.assertLess(estimates["network"].refused, estimates["whole"].refused)
        self.assertEqual(set(estimates), set(lab.METHODS))
        for point in estimates["network"].vectors:
            self.assertAlmostEqual(sum(v * v for v in point), 1)

    def test_training_is_reused(self):
        again = lab.detect(self.field, self.settings, .05, self.result.trained)
        self.assertIs(again.trained, self.result.trained)
        self.assertLessEqual(again.estimates["network"].refused,
                             self.result.estimates["network"].refused)

    def test_spreads_with_different_counts(self):
        # Las medias son 1 y 4. Los cuadrados suman 2 + 2 y quedan 5 − 2 grados de libertad.
        found = person_spreads(((0,), (2,), (3,), (4,), (5,)), (7, 7, 9, 9, 9))
        self.assertAlmostEqual(found[0], sqrt(4 / 3))

    def test_settings_and_cancellation(self):
        with self.assertRaises(ValueError):
            lab.prepare(lab.draw(6), 0)
        with self.assertRaises(ValueError):
            lab.learn(self.field, lab.Settings(5, 0, 1.0))
        with self.assertRaises(CancelledError):
            lab.learn(self.field, self.settings, cancelled=lambda: True)


if __name__ == "__main__":
    unittest.main()
