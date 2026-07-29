import unittest
from fastapi.testclient import TestClient

from backend.contracts import ManualScenarioInputs, MonteCarloReport, MonteCarloRequest
from backend.main import app
from backend.monte_carlo import run_monte_carlo_simulation


class TestMonteCarlo(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_run_monte_carlo_simulation(self):
        req = MonteCarloRequest(
            iterations=50,
            shock_variance=0.15,
            confidence_level=0.95,
            manual_inputs=ManualScenarioInputs(rates_up=0.50),
        )
        report = run_monte_carlo_simulation(req)

        self.assertIsInstance(report, MonteCarloReport)
        self.assertEqual(report.iterations_run, 50)
        self.assertEqual(report.confidence_level, 0.95)
        self.assertTrue(len(report.node_distributions) > 0)
        self.assertTrue(len(report.top_tail_risk_nodes) <= 5)

        rates_dist = report.node_distributions.get("rates")
        self.assertIsNotNone(rates_dist)
        if rates_dist:
            self.assertLessEqual(rates_dist.p05_stress, rates_dist.median_stress)
            self.assertLessEqual(rates_dist.median_stress, rates_dist.p95_stress)
            self.assertGreaterEqual(rates_dist.var_95, 0.0)

    def test_post_monte_carlo_simulation_api(self):
        payload = {
            "iterations": 20,
            "shock_variance": 0.10,
            "confidence_level": 0.95,
            "manual_inputs": {"rates_up": 0.30},
        }
        response = self.client.post("/simulation/monte-carlo", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["iterations_run"], 20)
        self.assertIn("node_distributions", data)
        self.assertIn("top_tail_risk_nodes", data)


if __name__ == "__main__":
    unittest.main()
