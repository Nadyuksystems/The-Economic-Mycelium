from __future__ import annotations

import unittest
from fastapi.testclient import TestClient

from backend.causal_sensitivity import (
    calculate_path_detail,
    find_all_paths,
    inspect_path_sensitivity,
)
from backend.main import app
from backend.sample_data import load_graph


class CausalSensitivityTest(unittest.TestCase):
    def setUp(self) -> None:
        self.graph = load_graph()
        self.client = TestClient(app)

    def test_find_all_paths(self) -> None:
        paths = find_all_paths(self.graph, "rates", "housing", max_depth=4)
        self.assertGreater(len(paths), 0)
        self.assertEqual(paths[0][0], "rates")
        self.assertEqual(paths[0][-1], "housing")

    def test_calculate_path_detail(self) -> None:
        detail = calculate_path_detail(self.graph, ["rates", "housing"], shock_magnitude=0.5)
        self.assertEqual(detail.path_nodes, ["rates", "housing"])
        self.assertIn("rates->housing", detail.path_edges)
        self.assertGreater(detail.marginal_sensitivity, 0)
        self.assertIsNotNone(detail.primary_bottleneck)

    def test_inspect_path_sensitivity(self) -> None:
        report = inspect_path_sensitivity(self.graph, "rates", "housing", shock_magnitude=0.5)
        self.assertEqual(report.source_node_id, "rates")
        self.assertEqual(report.target_node_id, "housing")
        self.assertGreater(len(report.paths), 0)
        self.assertIsNotNone(report.dominant_path)
        self.assertIn("Transmitting stress", report.summary_explanation)

    def test_post_causal_sensitivity_route(self) -> None:
        res = self.client.post(
            "/causal/sensitivity",
            json={"source_node_id": "rates", "target_node_id": "housing", "shock_magnitude": 0.4},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["source_node_id"], "rates")
        self.assertEqual(data["target_node_id"], "housing")
        self.assertIn("paths", data)
        self.assertGreater(len(data["paths"]), 0)

    def test_post_causal_sensitivity_not_found(self) -> None:
        res = self.client.post(
            "/causal/sensitivity",
            json={"source_node_id": "nonexistent_node", "target_node_id": "housing"},
        )
        self.assertEqual(res.status_code, 404)


if __name__ == "__main__":
    unittest.main()
