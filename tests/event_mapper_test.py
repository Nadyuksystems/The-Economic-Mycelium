import unittest

from fastapi.testclient import TestClient

from backend.event_mapper import UNKNOWN_EVENT_NOTICE, map_event_text
from backend.main import app
from backend.sample_data import find_event, load_graph
from backend.scenario import run_scenario


class EventMapperTests(unittest.TestCase):
    def test_port_strike_event_maps_to_shipping_delay(self):
        mapping = map_event_text("Port strike hits West Coast shipping.")

        self.assertTrue(mapping.matched)
        self.assertGreater(mapping.mapped_inputs.shipping_delay, 0)
        self.assertEqual(mapping.mapped_inputs.rates_up, 0)
        self.assertIsNone(mapping.suggested_preset_id)
        self.assertTrue(mapping.mapping_reasons)
        self.assertGreater(mapping.mapping_confidence, 0)

    def test_oil_refinery_event_maps_to_oil_price_shock(self):
        mapping = map_event_text("Oil prices spike after refinery disruption.")

        self.assertTrue(mapping.matched)
        self.assertGreater(mapping.mapped_inputs.oil_price_up, 0)
        self.assertEqual(mapping.mapped_inputs.shipping_delay, 0)

    def test_fed_rate_event_maps_to_rates_shock(self):
        mapping = map_event_text("Fed signals another rate hike.")

        self.assertTrue(mapping.matched)
        self.assertGreater(mapping.mapped_inputs.rates_up, 0)

    def test_consumer_demand_event_maps_to_consumer_demand_shock(self):
        mapping = map_event_text("Consumer demand weakens.")

        self.assertTrue(mapping.matched)
        self.assertGreater(mapping.mapped_inputs.consumer_demand_down, 0)

    def test_labor_event_maps_to_labor_pressure_shock(self):
        mapping = map_event_text("Labor union announces a hiring shortage.")

        self.assertTrue(mapping.matched)
        self.assertGreater(mapping.mapped_inputs.labor_pressure_up, 0)

    def test_risk_off_event_maps_to_risk_off_preset(self):
        mapping = map_event_text("Markets turn risk-off after bank stress.")

        self.assertTrue(mapping.matched)
        self.assertEqual(mapping.suggested_preset_id, "risk-off-sentiment-v0")
        self.assertEqual(
            [getattr(mapping.mapped_inputs, name) for name in type(mapping.mapped_inputs).model_fields],
            [0, 0, 0, 0, 0],
        )

    def test_unknown_event_produces_no_fake_mapping(self):
        mapping = map_event_text("A cat sat on a mat.")

        self.assertFalse(mapping.matched)
        self.assertEqual(mapping.mapping_confidence, 0)
        self.assertEqual(mapping.interpreted_event, UNKNOWN_EVENT_NOTICE)
        self.assertFalse(mapping.mapping_reasons)
        self.assertTrue(mapping.unsupported_terms)
        self.assertEqual(
            [getattr(mapping.mapped_inputs, name) for name in type(mapping.mapped_inputs).model_fields],
            [0, 0, 0, 0, 0],
        )

    def test_unknown_event_scenario_run_stays_calm(self):
        mapping = map_event_text("A cat sat on a mat.")

        result = run_scenario(
            load_graph(),
            find_event("fed-rate-hike-v0"),
            manual_inputs=mapping.mapped_inputs,
        )

        self.assertFalse(result.view.causal_trace.material_downstream_propagation)
        self.assertEqual(
            result.view.causal_trace.propagation_notice,
            "No material downstream propagation detected from this input.",
        )


class EventIngestRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_ingest_route_maps_shipping_event_and_produces_changed_trace(self):
        response = self.client.post(
            "/event/ingest",
            json={"event_text": "Port strike hits West Coast shipping."},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["mapping"]["matched"])
        self.assertGreater(payload["mapping"]["mapped_inputs"]["shipping_delay"], 0)
        self.assertEqual(payload["scenario"]["event"]["id"], "manual-scenario-v0")
        self.assertEqual(
            {root["node_id"] for root in payload["scenario"]["view"]["causal_trace"]["root_shocks"]},
            {"commodities"},
        )
        self.assertTrue(payload["scenario"]["view"]["causal_trace"]["material_downstream_propagation"])

    def test_ingest_route_risk_off_event_selects_preset(self):
        response = self.client.post(
            "/event/ingest",
            json={"event_text": "Markets turn risk-off after bank stress."},
        )

        payload = response.json()
        self.assertEqual(payload["mapping"]["suggested_preset_id"], "risk-off-sentiment-v0")
        self.assertEqual(payload["scenario"]["event"]["id"], "risk-off-sentiment-v0")
        self.assertEqual(
            {root["node_id"] for root in payload["scenario"]["view"]["causal_trace"]["root_shocks"]},
            {"market_sentiment"},
        )

    def test_ingest_route_unknown_event_does_not_fabricate_propagation(self):
        response = self.client.post(
            "/event/ingest",
            json={"event_text": "A cat sat on a mat."},
        )

        payload = response.json()
        self.assertFalse(payload["mapping"]["matched"])
        self.assertFalse(payload["scenario"]["view"]["causal_trace"]["material_downstream_propagation"])
        self.assertEqual(
            payload["scenario"]["view"]["causal_trace"]["propagation_notice"],
            "No material downstream propagation detected from this input.",
        )

    def test_ingest_route_explicit_manual_inputs_override_event_mapping(self):
        response = self.client.post(
            "/event/ingest",
            json={
                "event_text": "Port strike hits West Coast shipping.",
                "manual_inputs": {"rates_up": 0.4},
            },
        )

        payload = response.json()
        self.assertTrue(payload["mapping"]["matched"])
        self.assertGreater(payload["mapping"]["mapped_inputs"]["shipping_delay"], 0)
        self.assertEqual(
            {root["node_id"] for root in payload["scenario"]["view"]["causal_trace"]["root_shocks"]},
            {"rates"},
        )

    def test_ingest_route_rejects_missing_event_text(self):
        response = self.client.post("/event/ingest", json={})

        self.assertEqual(response.status_code, 422)

    def test_ingest_route_unknown_event_with_default_preset_id_stays_calm(self):
        # A default-valued selected_preset_id (e.g. an untouched dropdown)
        # must not be treated as an explicit fallback choice.
        response = self.client.post(
            "/event/ingest",
            json={
                "event_text": "A cat sat on a mat.",
                "selected_preset_id": "fed-rate-hike-v0",
            },
        )

        payload = response.json()
        self.assertFalse(payload["mapping"]["matched"])
        self.assertFalse(payload["scenario"]["view"]["causal_trace"]["material_downstream_propagation"])

    def test_ingest_route_unknown_event_with_non_default_selected_preset_uses_it(self):
        # A non-default selected_preset_id can only get there via a
        # deliberate user choice, so it is honored as an explicit fallback.
        response = self.client.post(
            "/event/ingest",
            json={
                "event_text": "A cat sat on a mat.",
                "selected_preset_id": "port-strike-v0",
            },
        )

        payload = response.json()
        self.assertFalse(payload["mapping"]["matched"])
        self.assertEqual(payload["scenario"]["event"]["id"], "port-strike-v0")
        self.assertTrue(payload["scenario"]["view"]["causal_trace"]["material_downstream_propagation"])


if __name__ == "__main__":
    unittest.main()
