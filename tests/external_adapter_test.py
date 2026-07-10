import json
import unittest
from pathlib import Path

from backend.external_adapter import (
    UNMAPPED_SIGNAL_NOTICE,
    ExternalSignal,
    normalize_signal,
)
from backend.sample_data import load_graph
from backend.scenario import run_scenario

FIXTURE_PATH = (
    Path(__file__).resolve().parents[1] / "backend" / "fixtures" / "sample_external_signals.json"
)


def _load_fixture_signals() -> list[ExternalSignal]:
    raw = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    return [ExternalSignal(**item) for item in raw]


class ExternalAdapterTests(unittest.TestCase):
    def test_fedfunds_signal_maps_to_rates_shock_with_provenance(self):
        signal = ExternalSignal(
            source="FRED",
            series_id="FEDFUNDS",
            value_change=1.00,
            unit="pct_points",
            as_of_date="2026-06-01",
        )

        result = normalize_signal(signal)

        self.assertTrue(result.matched)
        self.assertIsNone(result.unmapped_series_id)
        self.assertEqual(len(result.event.shocks), 1)
        shock = result.event.shocks[0]
        self.assertEqual(shock.nodeId, "rates")
        self.assertAlmostEqual(shock.shock, 0.5)
        self.assertEqual(len(result.event.source_provenance), 1)
        provenance = result.event.source_provenance[0]
        self.assertEqual(provenance.publisher, "FRED")
        self.assertIn("FEDFUNDS", provenance.id)
        self.assertIn("2026-06-01", provenance.id)

    def test_oil_signal_maps_to_energy_shock(self):
        signal = ExternalSignal(
            source="FRED",
            series_id="DCOILWTICO",
            value_change=12.50,
            unit="usd_per_bbl",
            as_of_date="2026-06-15",
        )

        result = normalize_signal(signal)

        self.assertTrue(result.matched)
        self.assertEqual(len(result.event.shocks), 1)
        shock = result.event.shocks[0]
        self.assertEqual(shock.nodeId, "energy")
        self.assertAlmostEqual(shock.shock, 0.25)

    def test_unknown_series_id_produces_explicit_unmapped_result(self):
        signal = ExternalSignal(
            source="FRED",
            series_id="UNKNOWN_SERIES_ID",
            value_change=3.0,
            unit="unspecified",
            as_of_date="2026-06-20",
        )

        result = normalize_signal(signal)

        self.assertFalse(result.matched)
        self.assertEqual(result.unmapped_series_id, "UNKNOWN_SERIES_ID")
        self.assertEqual(result.normalization_confidence, 0)
        self.assertEqual(result.interpreted_signal, UNMAPPED_SIGNAL_NOTICE)
        self.assertEqual(result.event.shocks, [])
        self.assertEqual(len(result.event.source_provenance), 1)

    def test_fixture_signals_load_and_normalize(self):
        signals = _load_fixture_signals()
        self.assertEqual(len(signals), 3)

        results = [normalize_signal(signal) for signal in signals]
        matched_flags = [result.matched for result in results]

        self.assertEqual(matched_flags, [True, True, False])

    def test_normalized_event_feeds_existing_engine_unchanged(self):
        signal = ExternalSignal(
            source="FRED",
            series_id="FEDFUNDS",
            value_change=1.00,
            unit="pct_points",
            as_of_date="2026-06-01",
        )
        result = normalize_signal(signal)

        scenario = run_scenario(load_graph(), result.event)

        self.assertTrue(scenario.view.causal_trace.material_downstream_propagation)
        self.assertEqual(
            {root.node_id for root in scenario.view.causal_trace.root_shocks},
            {"rates"},
        )

    def test_unmapped_signal_run_stays_calm(self):
        signal = ExternalSignal(
            source="FRED",
            series_id="UNKNOWN_SERIES_ID",
            value_change=3.0,
            unit="unspecified",
            as_of_date="2026-06-20",
        )
        result = normalize_signal(signal)

        scenario = run_scenario(load_graph(), result.event)

        self.assertFalse(scenario.view.causal_trace.material_downstream_propagation)
        self.assertEqual(
            scenario.view.causal_trace.propagation_notice,
            "No material downstream propagation detected from this input.",
        )


if __name__ == "__main__":
    unittest.main()
