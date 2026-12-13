import unittest
from model.engine import system_energy, poisson_rate_interval, weighted_score, validate_weights, hard_gates, WEIGHTS


class TestHIEM(unittest.TestCase):
    def test_energy_runtime(self):
        result = system_energy(0.018, 1.8, 200, 12, 0.8)
        self.assertAlmostEqual(result["average_system_power_w"], 0.0221666667, places=8)
        self.assertAlmostEqual(result["estimated_runtime_days"], 18.0451128, places=5)

    def test_event_energy_changes_runtime(self):
        low = system_energy(0.02, 1.0, 100, 12, 0.8)
        high = system_energy(0.02, 3.0, 100, 12, 0.8)
        self.assertGreater(low["estimated_runtime_days"], high["estimated_runtime_days"])

    def test_zero_failure_not_zero_upper_bound(self):
        result = poisson_rate_interval(0, 900)
        self.assertEqual(result["observed_rate_per_million_device_hours"], 0)
        self.assertGreater(result["ci95_upper_per_million_device_hours"], 3000)

    def test_positive_failure_rate(self):
        result = poisson_rate_interval(1, 2200)
        self.assertAlmostEqual(result["observed_rate_per_million_device_hours"], 454.54545, places=3)
        self.assertGreater(result["ci95_upper_per_million_device_hours"],
                           result["observed_rate_per_million_device_hours"])

    def test_weights_total(self):
        validate_weights(WEIGHTS)
        self.assertEqual(sum(WEIGHTS.values()), 100)

    def test_bad_weight_total_rejected(self):
        with self.assertRaises(ValueError):
            validate_weights({**WEIGHTS, "performance": 26})

    def test_score_bounds(self):
        ratings = {key: 1 for key in WEIGHTS}
        self.assertEqual(weighted_score(ratings), 20)
        ratings = {key: 5 for key in WEIGHTS}
        self.assertEqual(weighted_score(ratings), 100)

    def test_out_of_range_rating_rejected(self):
        ratings = {key: 3 for key in WEIGHTS}
        ratings["energy"] = 6
        with self.assertRaises(ValueError):
            weighted_score(ratings)

    def test_gate_missing_data_is_not_assessed(self):
        result = hard_gates(
            {"accuracy_pct": None, "latency_p95_ms": 20, "estimated_runtime_days": 20,
             "thermal_margin_c": 20, "security_capabilities_present": 7},
            {"min_accuracy_pct": 80, "max_latency_p95_ms": 100, "min_battery_days": 14,
             "min_thermal_margin_c": 10, "required_security_capabilities": 7},
        )
        self.assertEqual(result["checks"]["accuracy"]["status"], "NOT_ASSESSED")
        self.assertEqual(result["overall"], "NOT_ASSESSED")


if __name__ == "__main__":
    unittest.main()
