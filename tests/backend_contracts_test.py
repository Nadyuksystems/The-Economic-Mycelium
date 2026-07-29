import unittest
import math

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.contracts import EconomicGraph, ManualScenarioInputs, LODLevel
from backend.main import app
from backend.sample_data import find_event, load_events, load_graph
from backend.scenario import BOUNDARY_NOTICE, reset_scenario, run_scenario


class BackendContractTests(unittest.TestCase):
    def test_sample_graph_loads_as_normalized_contract(self):
        graph = load_graph()

        self.assertGreaterEqual(len(graph.nodes), 42)
        self.assertGreaterEqual(len(graph.edges), 12)

        for node in graph.nodes:
            for value in (
                node.stress,
                node.liquidity,
                node.inflation_heat,
                node.credit_stress,
                node.volatility,
                node.growth_pressure,
                node.resilience,
            ):
                self.assertGreaterEqual(value, 0)
                self.assertLessEqual(value, 1)

    def test_graph_contract_rejects_missing_edge_endpoint(self):
        graph = load_graph().model_dump(mode="json")
        graph["edges"][0]["target"] = "missing-node"

        with self.assertRaises(ValidationError):
            EconomicGraph.model_validate(graph)

    def test_scenario_run_result_stays_research_safe_and_bounded(self):
        graph = load_graph()
        event = load_events()[0]
        result = run_scenario(graph, event)

        self.assertEqual(result.state, "scenario_applied")
        self.assertEqual(len(result.propagation.timeline), 3)
        self.assertEqual(result.boundary_notice, BOUNDARY_NOTICE)

        boundary_text = result.boundary_notice.lower()
        self.assertIn("research stress view", boundary_text)
        self.assertIn("market-action guidance", boundary_text)
        self.assertIn("account-position guidance", boundary_text)
        self.assertIn("outcome promises", boundary_text)

        for node in result.propagation.finalGraph.nodes:
            self.assertGreaterEqual(node.stress, 0)
            self.assertLessEqual(node.stress, 1)

    def test_backend_scenario_view_matches_expected_v0_behavior(self):
        graph = load_graph().filter_by_lod(LODLevel.MACRO_ONLY)
        event = load_events()[0]
        result = run_scenario(graph, event)
        final = {node.id: node.stress for node in result.view.current_nodes}

        self.assertEqual(final["rates"], 1)
        self.assertEqual(final["homebuilders"], 0.71)
        self.assertEqual(final["housing"], 0.69)
        self.assertEqual(final["credit"], 0.57)
        self.assertEqual(
            [node.id for node in result.view.top_stressed_nodes],
            ["rates", "homebuilders", "housing", "credit"],
        )
        self.assertEqual(result.view.cluster_stress_summary[0].cluster, "rate_sensitive")
        self.assertEqual(result.view.cluster_stress_summary[0].average_stress, 0.7)
        self.assertTrue(result.view.edge_impacts)
        self.assertTrue(
            any(path.node_id == "housing" for path in result.view.causal_paths)
        )
        self.assertTrue(
            any(entry.kind == "causal_path" for entry in result.view.event_feed_entries)
        )
        self.assertEqual(
            next(
                change
                for change in result.view.baseline_changes
                if change.node_id == "rates"
            ).change,
            0.72,
        )

    def test_causal_trace_contract_is_deterministic_and_explains_major_movements(self):
        result = run_scenario(load_graph().filter_by_lod(LODLevel.MACRO_ONLY), load_events()[0])
        trace = result.view.causal_trace
        nodes = {node.node_id: node for node in trace.node_changes}
        edges = {(edge.source, edge.target): edge for edge in trace.edge_impacts}
        clusters = {cluster.cluster: cluster for cluster in trace.clusters}

        self.assertEqual(trace.state, "scenario_applied")
        self.assertEqual(trace.root_shocks[0].id, "fed-rate-hike-v0:rates:0")
        self.assertEqual(trace.root_shocks[0].wave, 1)
        self.assertIn("primary shock", trace.root_shocks[0].reason)
        self.assertEqual(nodes["rates"].classification, "direct")
        self.assertEqual(nodes["rates"].root_shock_ids, ["fed-rate-hike-v0:rates:0"])
        self.assertEqual(nodes["labor"].classification, "downstream")
        self.assertEqual(nodes["labor"].effect_order, 1)
        self.assertEqual(nodes["labor"].root_shock_ids, ["fed-rate-hike-v0:homebuilders:4"])
        self.assertIn("Homebuilders to Labor", nodes["labor"].reason)
        self.assertEqual(
            edges[("rates", "housing")].root_shock_ids,
            ["fed-rate-hike-v0:rates:0"],
        )
        self.assertIn("Higher rates", edges[("rates", "housing")].reason)
        self.assertEqual(clusters["rate_sensitive"].response, "amplified")
        self.assertEqual(clusters["rate_sensitive"].change, 0.39)
        self.assertIn("Rate Sensitive amplified", clusters["rate_sensitive"].reason)
        self.assertTrue(all(path.reason for path in trace.paths))
        self.assertTrue(all(0 <= path.confidence <= 1 for path in trace.paths))

    def test_manual_inputs_create_connected_trace_with_consistent_deltas(self):
        result = run_scenario(
            load_graph(),
            load_events()[0],
            manual_inputs=ManualScenarioInputs(rates_up=0.4, oil_price_up=0.3),
        )
        trace = result.view.causal_trace
        roots = {root.id: root for root in trace.root_shocks}
        nodes = {node.node_id: node for node in trace.node_changes}
        edge_keys = {f"{edge.source}->{edge.target}" for edge in trace.edge_impacts}
        baseline_changes = {change.node_id: change for change in result.view.baseline_changes}

        self.assertEqual(result.event.id, "manual-scenario-v0")
        self.assertEqual({root.node_id for root in roots.values()}, {"rates", "energy"})
        self.assertTrue(trace.material_downstream_propagation)
        self.assertIsNone(trace.propagation_notice)
        self.assertTrue(trace.downstream_node_ids)
        self.assertTrue(all(nodes[node_id].root_shock_ids for node_id in trace.direct_node_ids))
        self.assertTrue(all(edge.reason for edge in trace.edge_impacts))
        self.assertTrue(all(0 <= edge.confidence <= 1 for edge in trace.edge_impacts))
        self.assertTrue(all(0 <= node.confidence <= 1 for node in trace.node_changes))
        self.assertTrue(all(0 <= cluster.confidence <= 1 for cluster in trace.clusters))

        for downstream_id in trace.downstream_node_ids:
            path = next(path for path in trace.paths if path.node_ids[-1] == downstream_id)
            self.assertIn(path.root_shock_id, roots)
            self.assertGreater(len(path.edge_keys), 0)
            self.assertTrue(all(edge_key in edge_keys for edge_key in path.edge_keys))

        for node_id, change in baseline_changes.items():
            node = nodes[node_id]
            self.assertEqual(
                change.change,
                math.floor((node.current_stress - node.baseline_stress) * 100 + 0.5)
                / 100,
            )

        self.assertTrue(
            any(abs(cluster.change) >= 0.01 for cluster in trace.clusters)
        )
        self.assertTrue(all(cluster.reason for cluster in trace.clusters))

    def test_empty_or_low_impact_manual_inputs_do_not_create_downstream_trace(self):
        for manual_inputs in (
            ManualScenarioInputs(),
            ManualScenarioInputs(rates_up=0.005),
        ):
            result = run_scenario(
                load_graph(), load_events()[0], manual_inputs=manual_inputs
            )
            trace = result.view.causal_trace

            self.assertFalse(trace.material_downstream_propagation)
            self.assertEqual(trace.downstream_node_ids, [])
            self.assertEqual(trace.propagation_notice, "No material downstream propagation detected from this input.")
            self.assertFalse(any(path.effect_order > 0 for path in trace.paths))

    def test_scenario_library_has_three_distinct_local_presets(self):
        events = load_events()

        self.assertEqual(
            [event.id for event in events],
            ["fed-rate-hike-v0", "port-strike-v0", "risk-off-sentiment-v0"],
        )

    def test_port_strike_preset_produces_distinct_commodity_rooted_trace(self):
        result = run_scenario(load_graph(), find_event("port-strike-v0"))
        trace = result.view.causal_trace

        self.assertEqual(
            {root.node_id for root in trace.root_shocks}, {"commodities", "energy"}
        )
        self.assertIn("inflation", trace.downstream_node_ids)
        self.assertNotIn("rates", trace.direct_node_ids)
        self.assertNotIn("rates", trace.downstream_node_ids)
        self.assertTrue(trace.material_downstream_propagation)

    def test_risk_off_sentiment_preset_produces_distinct_single_root_trace(self):
        result = run_scenario(load_graph(), find_event("risk-off-sentiment-v0"))
        trace = result.view.causal_trace

        self.assertEqual(
            {root.node_id for root in trace.root_shocks}, {"market_sentiment"}
        )
        self.assertIn("credit", trace.downstream_node_ids)
        self.assertNotIn("rates", trace.direct_node_ids)
        self.assertTrue(trace.material_downstream_propagation)

    def test_reset_scenario_returns_baseline_view(self):
        graph = load_graph()
        event = load_events()[0]
        result = reset_scenario(graph, event)

        self.assertEqual(result.state, "baseline")
        self.assertEqual(result.view.state, "baseline")
        self.assertEqual(len(result.propagation.timeline), 1)
        self.assertEqual(result.view.current_nodes[0].stress, graph.nodes[0].stress)
        self.assertFalse(result.view.edge_impacts)
        self.assertTrue(
            all(change.change == 0 for change in result.view.baseline_changes)
        )
        self.assertEqual(result.view.event_feed_entries[0].kind, "baseline")
        self.assertEqual(result.view.causal_trace.state, "baseline")
        self.assertFalse(result.view.causal_trace.root_shocks)
        self.assertFalse(result.view.causal_trace.edge_impacts)
        self.assertTrue(
            all(
                node.classification == "baseline" and node.reason
                for node in result.view.causal_trace.node_changes
            )
        )


class BackendRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_route_describes_local_only_mode(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "mode": "local-sample",
                "external_apis": False,
                "database": False,
            },
        )

    def test_graph_and_events_routes_return_local_contracts(self):
        graph_response = self.client.get("/graph")
        events_response = self.client.get("/events")

        self.assertEqual(graph_response.status_code, 200)
        self.assertEqual(events_response.status_code, 200)
        self.assertGreaterEqual(len(graph_response.json()["nodes"]), 42)
        self.assertEqual(events_response.json()[0]["id"], "fed-rate-hike-v0")
        self.assertEqual(
            {event["id"] for event in events_response.json()},
            {"fed-rate-hike-v0", "port-strike-v0", "risk-off-sentiment-v0"},
        )

    def test_scenario_route_accepts_preset_event_id(self):
        response = self.client.post(
            "/scenario/run", json={"event_id": "port-strike-v0"}
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["event"]["id"], "port-strike-v0")
        self.assertEqual(
            {root["node_id"] for root in payload["view"]["causal_trace"]["root_shocks"]},
            {"commodities", "energy"},
        )

    def test_scenario_route_rejects_unknown_event_id(self):
        response = self.client.post(
            "/scenario/run", json={"event_id": "does-not-exist"}
        )

        self.assertEqual(response.status_code, 404)

    def test_scenario_routes_return_contract_envelopes(self):
        run_response = self.client.post("/scenario/run", json={"lod_level": 0})
        reset_response = self.client.post("/scenario/reset")

        self.assertEqual(run_response.status_code, 200)
        self.assertEqual(reset_response.status_code, 200)
        self.assertEqual(run_response.json()["state"], "scenario_applied")
        self.assertEqual(reset_response.json()["state"], "baseline")
        self.assertEqual(len(run_response.json()["propagation"]["timeline"]), 3)
        self.assertEqual(len(reset_response.json()["propagation"]["timeline"]), 1)
        self.assertEqual(run_response.json()["view"]["top_stressed_nodes"][0]["id"], "rates")
        self.assertEqual(run_response.json()["view"]["current_nodes"][0]["stress"], 1)
        self.assertEqual(reset_response.json()["view"]["current_nodes"][0]["stress"], 0.28)
        self.assertEqual(
            run_response.json()["view"]["causal_trace"]["root_shocks"][0]["id"],
            "fed-rate-hike-v0:rates:0",
        )
        self.assertEqual(
            run_response.json()["view"]["causal_trace"]["clusters"][0]["response"],
            "absorbed",
        )

    def test_scenario_route_accepts_explicit_manual_inputs(self):
        response = self.client.post(
            "/scenario/run",
            json={"manual_inputs": {"rates_up": 0.4, "oil_price_up": 0.3}},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["event"]["id"], "manual-scenario-v0")
        self.assertEqual(
            {root["node_id"] for root in payload["view"]["causal_trace"]["root_shocks"]},
            {"rates", "energy"},
        )
        self.assertTrue(
            payload["view"]["causal_trace"]["material_downstream_propagation"]
        )


if __name__ == "__main__":
    unittest.main()
