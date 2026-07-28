from __future__ import annotations

import unittest
from backend.contracts import MatrixShockInput, ScenarioRunRequest
from backend.sample_data import load_graph, find_event
from backend.scenario import run_scenario


class ShockMatrixTest(unittest.TestCase):
    def setUp(self) -> None:
        self.graph = load_graph()
        self.base_event = find_event("fed-rate-hike-v0")

    def test_matrix_shock_input_validation(self) -> None:
        valid_shock = MatrixShockInput(
            node_id="energy",
            magnitude=0.75,
            wave_delay=2,
            duration=3,
        )
        self.assertEqual(valid_shock.node_id, "energy")
        self.assertEqual(valid_shock.magnitude, 0.75)
        self.assertEqual(valid_shock.wave_delay, 2)

    def test_run_scenario_with_shock_matrix(self) -> None:
        matrix = [
            MatrixShockInput(node_id="rates", magnitude=0.40, wave_delay=0, duration=2),
            MatrixShockInput(node_id="energy", magnitude=0.60, wave_delay=1, duration=3),
            MatrixShockInput(node_id="credit", magnitude=0.50, wave_delay=2, duration=2),
        ]

        result = run_scenario(
            graph=self.graph,
            event=self.base_event,
            shock_matrix=matrix,
        )

        self.assertEqual(result.event.id, "matrix-scenario-v0")
        self.assertEqual(result.event.origin, "shock_matrix")
        self.assertEqual(len(result.event.shocks), 3)

        shocks_by_node = {s.nodeId: s for s in result.event.shocks}
        self.assertIn("rates", shocks_by_node)
        self.assertIn("energy", shocks_by_node)
        self.assertIn("credit", shocks_by_node)

        # Assert propagation timeline steps
        timeline = result.propagation.timeline
        self.assertGreaterEqual(len(timeline), 3)

        # Wave 1 (step 1): Rates is active (delay 0), Energy not active yet (delay 1)
        step1_rates = next(n for n in timeline[1].nodes if n.id == "rates")
        self.assertGreater(step1_rates.stress, 0.28)

    def test_scenario_run_request_serialization(self) -> None:
        req = ScenarioRunRequest(
            shock_matrix=[
                MatrixShockInput(node_id="housing", magnitude=0.35, wave_delay=1, duration=2)
            ]
        )
        data = req.model_dump(mode="json")
        self.assertIn("shock_matrix", data)
        self.assertEqual(data["shock_matrix"][0]["node_id"], "housing")


if __name__ == "__main__":
    unittest.main()
