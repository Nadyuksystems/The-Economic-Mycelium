import unittest
from fastapi.testclient import TestClient

from backend.contracts import (
    RegionalContagionMetrics,
    RegionalContagionReport,
    RegionalContagionSimRequest,
)
from backend.main import app
from backend.regional_contagion import (
    REGIONAL_NODES,
    TRADE_SPILLOVER_MATRIX,
    get_regional_nodes,
    get_trade_spillover_matrix,
    simulate_regional_contagion,
)


class TestRegionalContagion(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_regional_nodes_structure(self):
        nodes = get_regional_nodes()
        self.assertEqual(len(nodes), 6)
        self.assertIn("reg_us", nodes)
        self.assertIn("reg_eu", nodes)
        self.assertIn("reg_cn", nodes)
        self.assertIn("reg_jp", nodes)
        self.assertIn("reg_uk", nodes)
        self.assertIn("reg_em", nodes)

        us = nodes["reg_us"]
        self.assertEqual(us["currency_code"], "USD")
        self.assertEqual(us["fx_peg_type"], "FLOATING")

    def test_trade_spillover_matrix_symmetry(self):
        matrix = get_trade_spillover_matrix()
        self.assertIn("reg_us", matrix)
        self.assertIn("reg_eu", matrix["reg_us"])
        self.assertGreater(matrix["reg_us"]["reg_eu"], 0.0)

    def test_simulate_baseline_calm(self):
        req = RegionalContagionSimRequest(
            us_rate_shock_bps=0.0,
            global_trade_shock_pct=0.0,
            risk_off_sentiment=0.0,
        )
        report = simulate_regional_contagion(req, active_stress=0.0)

        self.assertIsInstance(report, RegionalContagionReport)
        self.assertEqual(report.scenario_id, "v3.3-regional-contagion-sim")
        self.assertGreaterEqual(report.contagion_spillover_index, 0.0)
        self.assertLessEqual(report.contagion_spillover_index, 1.0)
        self.assertEqual(len(report.regional_metrics), 6)

        # Baseline yields equal base yields
        us_metrics = report.regional_metrics["reg_us"]
        self.assertEqual(us_metrics.sovereign_spread_bps, REGIONAL_NODES["reg_us"]["base_sovereign_yield_bps"])
        self.assertEqual(us_metrics.risk_level, "CALM")

    def test_simulate_high_contagion_shock(self):
        req = RegionalContagionSimRequest(
            us_rate_shock_bps=300.0,
            global_trade_shock_pct=40.0,
            risk_off_sentiment=0.8,
        )
        report = simulate_regional_contagion(req)

        self.assertGreater(report.contagion_spillover_index, 0.40)
        self.assertTrue(len(report.top_vulnerable_regions) > 0)

        # Emerging Markets should see elevated FX volatility and sovereign spread
        em_metrics = report.regional_metrics["reg_em"]
        self.assertGreater(em_metrics.fx_volatility_pct, 10.0)
        self.assertGreater(em_metrics.sovereign_spread_bps, REGIONAL_NODES["reg_em"]["base_sovereign_yield_bps"])
        self.assertIn(em_metrics.risk_level, ["HIGH_CONTAGION", "SOVEREIGN_CRISIS", "MODERATE_SPILLOVER"])

    def test_post_contagion_simulate_api(self):
        response = self.client.post(
            "/contagion/simulate",
            json={
                "us_rate_shock_bps": 200.0,
                "global_trade_shock_pct": 25.0,
                "risk_off_sentiment": 0.5,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["scenario_id"], "v3.3-regional-contagion-sim")
        self.assertIn("contagion_spillover_index", data)
        self.assertIn("regional_metrics", data)

    def test_get_contagion_matrix_api(self):
        response = self.client.get("/contagion/matrix")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("reg_us", data)
        self.assertIn("reg_eu", data)


if __name__ == "__main__":
    unittest.main()
