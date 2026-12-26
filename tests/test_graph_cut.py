"""Flujo máximo, energía de Potts, ICM y expansión alfa."""

from concurrent.futures import CancelledError
from itertools import product
import random
import unittest

import numpy as np

from image_processing.lab import graph_cut as lab
from image_processing.lab.histogram_classes import prepare
from image_processing.operations.label_energy import (
    alpha_expansion, build_model, cheapest, energy, expand, icm, neighbor_pairs,
)
from image_processing.operations.max_flow import build_graph, cut_cost, minimum_cut


# Cuatro píxeles en fila. Los dos del centro prefieren la clase 1 por un punto.
ROW = ((0, 5), (1, 0), (1, 0), (0, 5))


class FlowTests(unittest.TestCase):
    def test_hand_example(self):
        graph = build_graph(2, ((0, 1),))
        # Entran 4, salen 3 y el arco central solo deja pasar 2.
        self.assertEqual(minimum_cut(graph, (4, -3), (2, 0)), (2, (True, False)))
        self.assertEqual(minimum_cut(graph, (4, -3), (9, 0)).flow, 3)
        # El arco de vuelta no sirve para ir.
        self.assertEqual(minimum_cut(graph, (4, -3), (0, 9)).flow, 0)

    def test_random_graphs_match_every_cut(self):
        source = random.Random(1)
        for _ in range(120):
            size = source.randint(2, 8)
            edges = [(p, q) for p in range(size) for q in range(p + 1, size) if source.random() < .5]
            graph = build_graph(size, edges)
            terminals = [source.randint(-9, 9) for _ in range(size)]
            capacities = [source.randint(0, 6) for _ in range(2 * len(edges))]
            cut = minimum_cut(graph, terminals, capacities)
            best = min(cut_cost(graph, terminals, capacities, side)
                       for side in product((False, True), repeat=size))
            self.assertAlmostEqual(cut.flow, best)
            # El flujo máximo es igual al costo del corte que lo certifica.
            self.assertAlmostEqual(cut_cost(graph, terminals, capacities, cut.side), best)

    def test_invalid_graphs_and_cancellation(self):
        with self.assertRaises(ValueError):
            build_graph(2, ((0, 0),))
        graph = build_graph(2, ((0, 1),))
        for terminals, capacities in (((1,), (1, 1)), ((1, -1), (1,)), ((1, -1), (-1, 0))):
            with self.assertRaises(ValueError):
                minimum_cut(graph, terminals, capacities)
        with self.assertRaises(CancelledError):
            minimum_cut(graph, (4, -3), (2, 0), cancelled=lambda: True)


class EnergyTests(unittest.TestCase):
    def test_pairs_and_contrast(self):
        self.assertEqual(neighbor_pairs(2, 2), ((0, 1, 1), (0, 2, 1), (1, 3, 1), (2, 3, 1)))
        self.assertEqual([(p, q) for p, q, d in neighbor_pairs(2, 2, 8) if d > 1], [(0, 3), (1, 2)])
        model = build_model((10, 10, 20), 3, ((0, 0),) * 3, 4, 10)
        np.testing.assert_allclose(model.weights, (4, 4 * np.exp(-.5)))
        for arguments in (((1, 2, 3), 2, ((0, 0),) * 3, 1), ((1, 2), 2, ((0, 0),) * 2, -1)):
            with self.assertRaises(ValueError):
                build_model(*arguments)

    def test_icm_stops_where_the_cut_continues(self):
        model = build_model((0,) * 4, 4, ROW, 2)
        start = cheapest(model)
        self.assertEqual((start, energy(model, start)), ((0, 1, 1, 0), (0, 4)))
        # Cambiar un solo píxel mueve la frontera sin quitarla y cuesta un punto más.
        self.assertEqual(icm(model, start).labels, start)
        cut = alpha_expansion(model, start)
        self.assertEqual((cut.labels, cut.history), ((0, 0, 0, 0), (4, 2)))
        # Un solo píxel aislado sí lo corrige ICM.
        single = build_model((0,) * 3, 3, (ROW[0], ROW[1], ROW[3]), 2)
        self.assertEqual(icm(single, (0, 1, 0)).labels, (0, 0, 0))

    def test_small_problems_against_every_labeling(self):
        source = random.Random(6)
        for size in (2, 3):
            for _ in range(12):
                costs = [[source.uniform(0, 4) for _ in range(size)] for _ in range(6)]
                model = build_model([source.randrange(50) for _ in range(6)], 3, costs, 1.5, 20, 8)
                every = [energy(model, labels).total for labels in product(range(size), repeat=6)]
                fit = alpha_expansion(model, cheapest(model))
                if size == 2:
                    self.assertAlmostEqual(fit.history[-1], min(every))
                    continue
                self.assertTrue(fit.converged)
                # La expansión garantiza menos del doble del mínimo.
                self.assertLessEqual(fit.history[-1], 2 * min(every) + 1e-9)
                for alpha in range(size):
                    moves = [energy(model, [alpha if take else k for k, take in zip(fit.labels, m)]).total
                             for m in product((False, True), repeat=6)]
                    self.assertAlmostEqual(min(moves), fit.history[-1])

    def test_one_expansion_is_the_best_move(self):
        source = random.Random(8)
        for _ in range(12):
            costs = [[source.uniform(0, 4) for _ in range(4)] for _ in range(6)]
            model = build_model((0,) * 6, 3, costs, 1)
            labels = [source.randrange(4) for _ in range(6)]
            best = min(energy(model, [2 if take else k for k, take in zip(labels, m)]).total
                       for m in product((False, True), repeat=6))
            self.assertAlmostEqual(energy(model, expand(model, labels, 2)).total, best)


class SceneTests(unittest.TestCase):
    def test_neighbors_break_the_histogram_limit(self):
        field = prepare(None, "gray", "figures", 20, 1)
        data = lab.detect(field, 4, "real", 2, 0, 4)
        score = {name: sum(r.estimate.scores) / 4 for name, r in data.estimates.items()}
        total = {name: r.energy.total for name, r in data.estimates.items()}
        self.assertLess(score["alone"], .7)
        self.assertGreater(score["cut"], .98)
        self.assertGreater(score["cut"], score["icm"] + .02)
        self.assertTrue(total["cut"] < total["icm"] < total["alone"])
        # Con λ = 2 el mínimo cuesta menos que la respuesta correcta.
        self.assertLess(total["cut"], data.known.total)
        self.assertFalse(data.estimates["alone"].changed_view.any())

    def test_image_one_class_and_errors(self):
        image = np.array([[10, 10, 200], [10, 90, 200]], dtype=np.uint8)
        field = prepare(image, "gray", "image", 0, 1)
        data = lab.detect(field, 1, "mixture", 2, 0, 8)
        self.assertEqual(data.estimates["cut"].labels, (0,) * 6)
        self.assertIsNone(data.known)
        two = lab.detect(field, 2, "mixture", 0, 0, 4).estimates
        self.assertEqual(two["cut"].labels, two["alone"].labels)
        with self.assertRaises(ValueError):
            lab.detect(field, 2, "real", 2, 0, 4)


if __name__ == "__main__":
    unittest.main()
