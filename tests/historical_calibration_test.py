import unittest

from backend.calibration import calibrate
from backend.contracts import LODLevel
from backend.historical_scenarios import (
    HISTORICAL_SCENARIOS,
    find_historical_scenario,
)
from backend.sample_data import load_graph
from backend.scenario import run_scenario


class HistoricalCalibrationTests(unittest.TestCase):
    def test_registry_contains_five_curated_scenarios(self):
        self.assertEqual(len(HISTORICAL_SCENARIOS), 5)
        self.assertEqual(
            [scenario.event.id for scenario in HISTORICAL_SCENARIOS],
            [
                "2008-housing-crisis-v0",
                "1973-oil-shock-v0",
                "2000-dotcom-bubble-v0",
                "2020-liquidity-crunch-v0",
                "1980-inflation-shock-v0",
            ],
        )

    def test_2008_housing_crisis_calibrates_to_match(self):
        scenario = find_historical_scenario("2008-housing-crisis-v0")
        result = run_scenario(load_graph().filter_by_lod(LODLevel.MACRO_ONLY), scenario.event)
        calibration = calibrate(result.view, scenario.expected)

        self.assertEqual(calibration.node_verdict, "match")
        self.assertEqual(
            calibration.matched_stressed_nodes,
            ["housing", "credit", "regional_banks", "homebuilders"],
        )
        self.assertEqual(calibration.missing_stressed_nodes, [])

        self.assertEqual(calibration.cluster_verdict, "match")
        self.assertEqual(calibration.missing_clusters, [])

        self.assertEqual(calibration.pathway_verdict, "match")
        self.assertTrue(calibration.pathway_holds)
        self.assertEqual(calibration.pathway_missing_nodes, [])
        self.assertEqual(calibration.verdict, "match")

    def test_1973_oil_shock_calibrates_to_match(self):
        scenario = find_historical_scenario("1973-oil-shock-v0")
        result = run_scenario(load_graph().filter_by_lod(LODLevel.MACRO_ONLY), scenario.event)
        calibration = calibrate(result.view, scenario.expected)

        self.assertEqual(
            sorted(calibration.matched_stressed_nodes),
            sorted(["energy", "commodities", "inflation"]),
        )
        self.assertEqual(calibration.cluster_verdict, "match")
        self.assertEqual(calibration.missing_clusters, [])

    def test_2000_dotcom_bubble_calibrates_to_match(self):
        scenario = find_historical_scenario("2000-dotcom-bubble-v0")
        result = run_scenario(load_graph().filter_by_lod(LODLevel.MACRO_ONLY), scenario.event)
        calibration = calibrate(result.view, scenario.expected)

        self.assertEqual(
            sorted(calibration.matched_stressed_nodes),
            sorted(["market_sentiment", "credit"]),
        )
        self.assertEqual(calibration.cluster_verdict, "match")
        self.assertEqual(calibration.missing_clusters, [])

    def test_2020_liquidity_crunch_calibrates_to_match(self):
        scenario = find_historical_scenario("2020-liquidity-crunch-v0")
        result = run_scenario(load_graph().filter_by_lod(LODLevel.MACRO_ONLY), scenario.event)
        calibration = calibrate(result.view, scenario.expected)

        self.assertEqual(
            sorted(calibration.matched_stressed_nodes),
            sorted(["liquidity", "credit", "regional_banks"]),
        )
        self.assertEqual(calibration.cluster_verdict, "match")
        self.assertEqual(calibration.missing_clusters, [])

    def test_1980_inflation_shock_calibrates_to_match(self):
        scenario = find_historical_scenario("1980-inflation-shock-v0")
        result = run_scenario(load_graph().filter_by_lod(LODLevel.MACRO_ONLY), scenario.event)
        calibration = calibrate(result.view, scenario.expected)

        self.assertEqual(
            sorted(calibration.matched_stressed_nodes),
            sorted(["rates", "inflation", "housing"]),
        )
        self.assertEqual(calibration.cluster_verdict, "match")
        self.assertEqual(calibration.missing_clusters, [])

        self.assertEqual(calibration.pathway_verdict, "match")
        self.assertTrue(calibration.pathway_holds)
        self.assertEqual(calibration.pathway_missing_nodes, [])
        self.assertEqual(calibration.verdict, "match")

    def test_calibrate_reports_missing_stressed_node_as_mismatch(self):
        scenario = find_historical_scenario("1973-oil-shock-v0")
        result = run_scenario(load_graph().filter_by_lod(LODLevel.MACRO_ONLY), scenario.event)
        bad_expected = scenario.expected.model_copy(
            update={"expected_stressed_nodes": ["market_sentiment"]}
        )

        calibration = calibrate(result.view, bad_expected)

        self.assertEqual(calibration.node_verdict, "mismatch")
        self.assertEqual(calibration.missing_stressed_nodes, ["market_sentiment"])
        self.assertEqual(calibration.matched_stressed_nodes, [])
        self.assertEqual(calibration.verdict, "mismatch")

    def test_calibrate_reports_partial_when_only_some_expected_nodes_present(self):
        scenario = find_historical_scenario("2008-housing-crisis-v0")
        result = run_scenario(load_graph(), scenario.event)
        bad_expected = scenario.expected.model_copy(
            update={"expected_stressed_nodes": ["housing", "market_sentiment"]}
        )

        calibration = calibrate(result.view, bad_expected)

        self.assertEqual(calibration.node_verdict, "partial")
        self.assertEqual(calibration.matched_stressed_nodes, ["housing"])
        self.assertEqual(calibration.missing_stressed_nodes, ["market_sentiment"])
        self.assertEqual(calibration.verdict, "partial")

    def test_calibrate_reports_pathway_mismatch_when_node_never_reached(self):
        scenario = find_historical_scenario("1973-oil-shock-v0")
        result = run_scenario(load_graph(), scenario.event)
        bad_expected = scenario.expected.model_copy(
            update={"expected_causal_pathway": ["energy", "regional_banks"]}
        )

        calibration = calibrate(result.view, bad_expected)

        self.assertEqual(calibration.pathway_verdict, "mismatch")
        self.assertFalse(calibration.pathway_holds)
        self.assertEqual(calibration.pathway_missing_nodes, ["regional_banks"])

    def test_calibrate_reports_pathway_partial_when_order_is_reversed(self):
        scenario = find_historical_scenario("1973-oil-shock-v0")
        result = run_scenario(load_graph(), scenario.event)
        bad_expected = scenario.expected.model_copy(
            update={"expected_causal_pathway": ["inflation", "energy"]}
        )

        calibration = calibrate(result.view, bad_expected)

        self.assertEqual(calibration.pathway_verdict, "partial")
        self.assertFalse(calibration.pathway_holds)
        self.assertEqual(calibration.pathway_missing_nodes, [])

    def test_all_historical_scenarios_run_through_real_engine_without_error(self):
        graph = load_graph().filter_by_lod(LODLevel.MACRO_ONLY)

        for scenario in HISTORICAL_SCENARIOS:
            result = run_scenario(graph, scenario.event)
            calibration = calibrate(result.view, scenario.expected)

            self.assertEqual(result.state, "scenario_applied")
            self.assertEqual(calibration.verdict, "match")


if __name__ == "__main__":
    unittest.main()
