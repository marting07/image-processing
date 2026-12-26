"""Unión de regiones por aristas y por energía."""

from concurrent.futures import CancelledError
import random
import unittest

from image_processing.lab import region_merging as lab
from image_processing.operations.label_energy import neighbor_pairs
from image_processing.operations.region_merging import Merging, merge_edges, merge_energy


class MergingTests(unittest.TestCase):
    def test_hand_example(self):
        row = (10, 12, 30, 31)
        two = Merging((0, 0, 1, 1), (2, 2), (11, 30.5), 0)
        self.assertEqual(merge_edges(row, 4, 4), two)
        # Las parejas cuestan 0.5 y 2. Unir las dos regiones añade 380.25.
        for scale, regions in ((1.9, 3), (2, 2), (380, 2), (380.25, 1)):
            self.assertEqual(len(merge_energy(row, 4, scale).sizes), regions)
        self.assertEqual(merge_energy(row, 4, 100), two)

    def test_ramp_leaks_through_edges_only(self):
        ramp = (10, 14, 18, 22)
        self.assertEqual(merge_edges(ramp, 4, 4).sizes, (4,))
        self.assertEqual(merge_energy(ramp, 4, 20).labels, (0, 0, 1, 1))

    def test_minimum_size_joins_the_weakest_edge(self):
        row = (10, 10, 50, 80, 80)
        self.assertEqual(merge_edges(row, 5, 0).sizes, (2, 1, 2))
        # 50 está a 40 de la izquierda y a 30 de la derecha.
        found = merge_edges(row, 5, 0, 2)
        self.assertEqual((found.labels, found.small), ((0, 0, 1, 1, 1), 1))

    def test_connectivity(self):
        diagonal = (0, 9, 9, 0)
        self.assertEqual(len(merge_edges(diagonal, 2, 0).sizes), 4)
        self.assertEqual(len(merge_edges(diagonal, 2, 0, connectivity=8).sizes), 2)

    def test_partition_is_connected_and_no_cheap_pair_remains(self):
        source = random.Random(3)
        for _ in range(40):
            width, height = source.randint(1, 9), source.randint(1, 9)
            values = [source.randint(0, 60) for _ in range(width * height)]
            pairs = [(p, q) for p, q, _ in neighbor_pairs(width, height)]
            scale = source.choice((0, 50, 200, 800))
            for found in (merge_energy(values, width, scale), merge_edges(values, width, scale, 3)):
                self.assertEqual(sum(found.sizes), len(values))
                for region, (size, mean) in enumerate(zip(found.sizes, found.means)):
                    members = [p for p, label in enumerate(found.labels) if label == region]
                    self.assertEqual(len(members), size)
                    self.assertAlmostEqual(sum(values[p] for p in members) / size, mean)
                # Las zonas conexas de las etiquetas son las mismas regiones.
                self.assertEqual(merge_edges(found.labels, width, 0).labels, found.labels)
            self.assertGreaterEqual(min(found.sizes), min(3, len(values)))
            found = merge_energy(values, width, scale)
            borders = {}
            for p, q in pairs:
                a, b = sorted((found.labels[p], found.labels[q]))
                if a != b:
                    borders[a, b] = borders.get((a, b), 0) + 1
            for (a, b), length in borders.items():
                n, m = found.sizes[a], found.sizes[b]
                added = n * m / (n + m) * (found.means[a] - found.means[b]) ** 2
                self.assertGreater(added / length, scale)

    def test_invalid_input_and_cancellation(self):
        for values, width, scale in (((), 1, 1), ((1, 2, 3), 2, 1), ((1, 2), 2, -1),
                                     ((1, 2), 2, float("nan"))):
            for merge in (merge_edges, merge_energy):
                with self.assertRaises(ValueError):
                    merge(values, width, scale)
        with self.assertRaises(ValueError):
            merge_edges((1, 2), 2, 1, 0)
        with self.assertRaises(ValueError):
            merge_energy((1, 2), 2, 1, 0)
        for merge in (merge_edges, merge_energy):
            with self.assertRaises(CancelledError):
                merge((1, 2), 2, 1, cancelled=lambda: True)


class LaboratoryTests(unittest.TestCase):
    def test_classes_come_from_region_means(self):
        merging = Merging((0, 1, 2, 3), (5, 1, 4, 2), (10.2, 90, 12, 200), 0)
        groups, kinds = lab.classify(merging, 3)
        self.assertEqual(kinds, (0, 1, 0, 2))
        self.assertAlmostEqual(groups[0].mean, (5 * 10 + 4 * 12) / 9)
        # Con dos medias distintas no hay tres clases.
        self.assertEqual(len(lab.classify(Merging((0, 1), (1, 1), (5, 9), 0), 3)[0]), 2)

    def test_scene_recovers_its_regions_when_the_histogram_fails(self):
        field = lab.prepare(None, "gray", "figures", 20, 1, 4)
        self.assertEqual(field.known, 7)
        found = lab.detect(field, 5000, 50, 50).estimates
        self.assertEqual(tuple(found), lab.METHODS)
        score = {name: sum(r.estimate.scores) / 4 for name, r in found.items()}
        self.assertEqual(len(found["energy"].sizes), 7)
        self.assertGreater(score["energy"], 0.99)
        self.assertGreater(score["edges"], 0.95)
        # La mezcla se equivoca de clases y el corte hereda el error.
        self.assertLess(score["cut"], 0.7)
        self.assertGreater(len(found["alone"].sizes), 1000)
        for r in found.values():
            self.assertEqual(sum(r.sizes), field.plane.size)


if __name__ == "__main__":
    unittest.main()
