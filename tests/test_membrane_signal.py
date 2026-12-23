import unittest

from image_processing.operations.membrane_signal import signal_study


class MembraneSignalTests(unittest.TestCase):
    def assert_samples(self, actual, expected):
        for value, reference in zip(actual, expected, strict=True):
            self.assertAlmostEqual(value, reference, delta=1e-9)

    def test_edge_impulse_distinguishes_free_chain_from_ring(self):
        study = signal_study((1, 0, 0, 0), 1)
        self.assert_samples(study.free, (13/21, 5/21, 2/21, 1/21))
        self.assert_samples(study.periodic, (7/15, 3/15, 2/15, 3/15))

    def test_gain_and_energy_at_both_weights(self):
        data = (1, 0, 0, 0)
        for weight, free_energy, ring_energy in (
            (1, 0.380952381, 0.533333333),
            (1000, 0.749126310, 0.749687641),
        ):
            study = signal_study(data, weight)
            side = 1 / (1 + 2 * weight)
            self.assert_samples(study.gain, (1, side, 1 / (1 + 4 * weight), side))
            for start, output, expected in (
                (1, study.free, free_energy), (0, study.periodic, ring_energy)
            ):
                fidelity = sum((output[i] - data[i]) ** 2 for i in range(4))
                roughness = sum((output[i] - output[i - 1]) ** 2 for i in range(start, 4))
                total = fidelity + weight * roughness
                self.assertAlmostEqual(total, expected, delta=1e-9)
                self.assertLess(total, weight * (2 - start))

    def test_spatial_equations_and_mean_for_even_and_odd_lengths(self):
        for data in ((1, 0, 0, 0), (3, -7, 2, 6, 1)):
            for weight in (0, 1, 1000):
                study = signal_study(data, weight)
                for output, residual, ring in (
                    (study.free, study.free_residual, False),
                    (study.periodic, study.periodic_residual, True),
                ):
                    # Acumular las dos fuerzas opuestas de cada resorte.
                    errors = [value - g for value, g in zip(output, data, strict=True)]
                    for i in range(0 if ring else 1, len(data)):
                        force = weight * (output[i] - output[i - 1])
                        errors[i] += force
                        errors[i - 1] -= force
                    self.assertAlmostEqual(max(map(abs, errors)), residual, delta=1e-12)
                    self.assertLess(residual, 1e-9)
                    self.assertAlmostEqual(sum(output), sum(data), delta=1e-9)
                    if weight == 0:
                        self.assert_samples(output, data)

    def test_single_sample_constant_and_double_neighbor(self):
        for data in ((-2,), (5,) * 7):
            study = signal_study(data, 1000)
            self.assert_samples(study.free, data)
            self.assert_samples(study.periodic, data)
        pair = signal_study((1, -1), 1)
        self.assert_samples(pair.free, (1/3, -1/3))
        self.assert_samples(pair.periodic, (1/5, -1/5))

    def test_invalid_data_and_weight(self):
        for data, weight in (((), 1), ((1,), -1), ((1,), float("nan")), ((float("inf"),), 1)):
            with self.assertRaises(ValueError):
                signal_study(data, weight)
        for data, weight in (((True,), 1), ((1j,), 1), ((1,), False)):
            with self.assertRaises(TypeError):
                signal_study(data, weight)
