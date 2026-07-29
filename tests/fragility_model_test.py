import unittest
from backend.contracts import FinancialFragilityMetrics, FragilityAssessmentReport
from backend.fragility_model import calculate_sector_fragility, assess_financial_fragility
from backend.sample_data import load_graph
from backend.scenario import run_scenario


class FragilityModelTestCase(unittest.TestCase):
    def test_calculate_sector_fragility_deterministic(self) -> None:
        metrics = calculate_sector_fragility(
            sector_id="gics_software",
            sector_name="Software & Services",
            leverage_ratio=1.8,
            stress_level=0.2,
            rate_shock_bps=150.0,
        )
        self.assertIsInstance(metrics, FinancialFragilityMetrics)
        self.assertEqual(metrics.sector_id, "gics_software")
        self.assertGreaterEqual(metrics.icr_stressed, 0.1)
        self.assertLessEqual(metrics.fragility_score, 1.0)
        self.assertIn(metrics.distress_flag, ["SAFE", "WATCHLIST", "ELEVATED_RISK", "DEBT_DISTRESS"])

    def test_high_leverage_sector_fragility(self) -> None:
        reit_metrics = calculate_sector_fragility(
            sector_id="gics_reits",
            sector_name="Real Estate Investment Trusts",
            leverage_ratio=4.8,
            stress_level=0.7,
            rate_shock_bps=250.0,
        )
        self.assertEqual(reit_metrics.distress_flag, "DEBT_DISTRESS")
        self.assertGreater(reit_metrics.fragility_score, 0.65)

    def test_assess_financial_fragility_full_scenario(self) -> None:
        from backend.sample_data import load_events
        graph = load_graph()
        event = load_events()[0]
        scenario_result = run_scenario(graph=graph, event=event)
        report = assess_financial_fragility(scenario_result.model_dump())

        self.assertIsInstance(report, FragilityAssessmentReport)
        self.assertEqual(len(report.sector_metrics), 24)
        self.assertIn("gics_software", report.sector_metrics)
        self.assertIn("gics_reits", report.sector_metrics)
        self.assertIsInstance(report.high_fragility_sectors, list)


if __name__ == "__main__":
    unittest.main()
