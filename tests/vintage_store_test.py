from __future__ import annotations

import unittest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app
from backend.vintage_store import VintageStore


class VintageStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = VintageStore(":memory:")
        self.store.seed_from_registry()

    def test_schema_initialization_and_seeding(self) -> None:
        summary = self.store.get_all_vintages_summary()
        self.assertEqual(summary["series_count"], 12)
        series_ids = {s["series_id"] for s in summary["series"]}
        self.assertIn("FEDFUNDS", series_ids)
        self.assertIn("GDP", series_ids)
        self.assertIn("UNRATE", series_ids)

    def test_save_raw_snapshot_and_observations(self) -> None:
        dummy_hash = "a" * 64
        self.store.save_raw_snapshot(
            series_id="FEDFUNDS",
            provider="FRED",
            payload_json='{"observations": []}',
            payload_hash=dummy_hash,
            retrieved_at="2026-07-27T12:00:00Z",
        )

        obs_data = [
            {"date": "2024-01-01", "value": 5.25},
            {"date": "2024-02-01", "value": 5.33},
        ]
        inserted = self.store.save_observations(
            series_id="FEDFUNDS",
            observations=obs_data,
            raw_snapshot_hash=dummy_hash,
            vintage_date="2024-02-05",
        )
        self.assertEqual(inserted, 2)

        results = self.store.get_series_observations("FEDFUNDS")
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["observation_date"], "2024-01-01")
        self.assertEqual(results[0]["value"], 5.25)
        self.assertEqual(results[1]["value"], 5.33)

    def test_as_of_date_vintage_filtering(self) -> None:
        hash_v1 = "1" * 64
        hash_v2 = "2" * 64

        self.store.save_raw_snapshot("FEDFUNDS", "FRED", "{}", hash_v1, "2024-01-02T00:00:00Z")
        self.store.save_raw_snapshot("FEDFUNDS", "FRED", "{}", hash_v2, "2024-02-01T00:00:00Z")

        # Initial vintage published 2024-01-02
        self.store.save_observations(
            series_id="FEDFUNDS",
            observations=[{"date": "2024-01-01", "value": 5.25}],
            raw_snapshot_hash=hash_v1,
            vintage_date="2024-01-02",
        )

        # Revised vintage published 2024-02-01
        self.store.save_observations(
            series_id="FEDFUNDS",
            observations=[{"date": "2024-01-01", "value": 5.30}],
            raw_snapshot_hash=hash_v2,
            vintage_date="2024-02-01",
        )

        # Query as of 2024-01-15 -> Should get initial value 5.25
        obs_jan = self.store.get_series_observations("FEDFUNDS", as_of_date="2024-01-15")
        self.assertEqual(len(obs_jan), 1)
        self.assertEqual(obs_jan[0]["value"], 5.25)

        # Query as of 2024-02-15 -> Should get revised value 5.30
        obs_feb = self.store.get_series_observations("FEDFUNDS", as_of_date="2024-02-15")
        self.assertEqual(len(obs_feb), 1)
        self.assertEqual(obs_feb[0]["value"], 5.30)

    def test_manifest_indexing(self) -> None:
        dummy_hash = "f" * 64
        self.store.save_raw_snapshot("GDP", "BEA", "{}", dummy_hash, "2026-07-27T12:00:00Z")
        self.store.save_manifest(
            manifest_id="manifest-gdp-001",
            series_id="GDP",
            raw_payload_hash=dummy_hash,
            event_hash="e" * 64,
            causal_trace_hash="c" * 64,
            ingested_at="2026-07-27T12:00:00Z",
        )

    def test_api_vintage_endpoints(self) -> None:
        client = TestClient(app)
        res_summary = client.get("/data/vintages/summary")
        self.assertEqual(res_summary.status_code, 200)
        data_summary = res_summary.json()
        self.assertEqual(data_summary["series_count"], 12)

        res_vintages = client.get("/data/series/FEDFUNDS/vintages")
        self.assertEqual(res_vintages.status_code, 200)
        data_vintages = res_vintages.json()
        self.assertEqual(data_vintages["series_id"], "FEDFUNDS")
        self.assertIn("observations", data_vintages)


if __name__ == "__main__":
    unittest.main()
