"""Tests for registered-pack refresh and LKG compound runs."""

from __future__ import annotations

import json
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from backend.bea_client import BEA_API_KEY_ENV_VAR
from backend.bls_client import BLS_API_KEY_ENV_VAR
from backend.external_adapter import ExternalSignal
from backend.live_ingestion import ingest_live_bea, ingest_live_bls
from backend.main import app
from backend.pack_refresh import (
    normalize_fixture_pack_local,
    refresh_registered_pack,
    run_from_latest_known_good,
)
from backend.provider_replay import parse_bea_time_period, parse_bls_year_period
from backend.sample_data import load_graph
from backend.source_registry import load_source_registry

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BEA_FIXTURE_ROOT = PROJECT_ROOT / "backend" / "fixtures" / "bea_raw"
BLS_FIXTURE_ROOT = PROJECT_ROOT / "backend" / "fixtures" / "bls_raw"
RETRIEVED_AT = datetime(2026, 6, 16, 12, 0, tzinfo=timezone.utc)


def _bea_payload(series_id: str) -> dict:
    return json.loads((BEA_FIXTURE_ROOT / f"{series_id}.json").read_text(encoding="utf-8"))


def _bls_payload(series_id: str) -> dict:
    return json.loads((BLS_FIXTURE_ROOT / f"{series_id}.json").read_text(encoding="utf-8"))


def _mock_client(payload: dict) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    return httpx.Client(transport=httpx.MockTransport(handler))


class PackRefreshTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_time_period_parsers(self):
        self.assertEqual(parse_bea_time_period("2026Q2"), date(2026, 4, 1))
        self.assertEqual(parse_bea_time_period("2026M05"), date(2026, 5, 1))
        self.assertEqual(parse_bls_year_period("2026", "M05"), date(2026, 5, 1))
        self.assertEqual(parse_bls_year_period("2026", "Q02"), date(2026, 4, 1))

    def test_refresh_pack_without_keys_marks_key_missing(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (
                patch("backend.pack_refresh.get_fred_api_key", return_value=None),
                patch("backend.pack_refresh.get_bea_api_key", return_value=None),
                patch("backend.pack_refresh.get_bls_api_key", return_value=None),
            ):
                report = refresh_registered_pack(data_root=root)

        self.assertTrue(report.outcomes)
        self.assertTrue(all(row.status == "key_missing" for row in report.outcomes))
        self.assertEqual(report.skipped_count, 0)
        self.assertEqual(report.fetched_count, 0)
        self.assertEqual(report.freshness.fresh_count, 0)

    def test_refresh_pack_route_without_key(self):
        with (
            patch("backend.pack_refresh.get_fred_api_key", return_value=None),
            patch("backend.pack_refresh.get_bea_api_key", return_value=None),
            patch("backend.pack_refresh.get_bls_api_key", return_value=None),
        ):
            response = self.client.post("/signal/refresh-pack")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("outcomes", data)
        self.assertIn("freshness", data)
        self.assertEqual(data["fetched_count"], 0)
        self.assertEqual(data["skipped_count"], 0)

    def test_bea_and_bls_fixture_ingest_promotes_lkg_and_runs(self):
        registry = load_source_registry()
        graph = load_graph()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.dict("os.environ", {BEA_API_KEY_ENV_VAR: "test-bea-key"}):
                ingest_live_bea(
                    "GDP",
                    client=_mock_client(_bea_payload("GDP")),
                    data_root=root,
                    retrieved_at=RETRIEVED_AT,
                    registry=registry,
                    graph=graph,
                )
            with patch.dict("os.environ", {BLS_API_KEY_ENV_VAR: "test-bls-key"}):
                ingest_live_bls(
                    "PPIACO",
                    client=_mock_client(_bls_payload("PPIACO")),
                    data_root=root,
                    retrieved_at=RETRIEVED_AT,
                    registry=registry,
                    graph=graph,
                )
            result = run_from_latest_known_good(
                data_root=root,
                registry=registry,
                graph=graph,
            )

        self.assertIn("GDP", result.series_used)
        self.assertIn("PPIACO", result.series_used)
        node_ids = {shock.nodeId for shock in result.event.shocks}
        self.assertIn("consumer", node_ids)
        self.assertIn("commodities", node_ids)
        self.assertEqual(result.provenance_label, "live")

    def test_refresh_pack_fetches_bea_when_only_bea_key_present(self):
        registry = load_source_registry()
        graph = load_graph()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (
                patch("backend.pack_refresh.get_fred_api_key", return_value=None),
                patch("backend.pack_refresh.get_bea_api_key", return_value="test-bea-key"),
                patch("backend.pack_refresh.get_bls_api_key", return_value=None),
                patch.dict("os.environ", {BEA_API_KEY_ENV_VAR: "test-bea-key"}),
            ):
                report = refresh_registered_pack(
                    client=_mock_client(_bea_payload("GDP")),
                    data_root=root,
                    registry=registry,
                    graph=graph,
                )

        bea_rows = [row for row in report.outcomes if row.provider == "BEA"]
        self.assertTrue(bea_rows)
        self.assertTrue(all(row.status == "fetched" for row in bea_rows))
        fred_rows = [row for row in report.outcomes if row.provider == "FRED"]
        self.assertTrue(all(row.status == "key_missing" for row in fred_rows))
        self.assertGreater(report.fetched_count, 0)
        self.assertEqual(report.skipped_count, 0)

    def test_run_from_lkg_without_pointers_returns_404(self):
        with TemporaryDirectory() as tmp:
            with patch("backend.pack_refresh.DEFAULT_DATA_ROOT", Path(tmp)):
                response = self.client.post("/signal/run-from-lkg")
        self.assertEqual(response.status_code, 404)

    def test_fixture_pack_local_builds_compound_event(self):
        signals = [
            ExternalSignal(
                source="FRED",
                series_id="FEDFUNDS",
                value_change=1.0,
                unit="pct_points",
                as_of_date="2026-06-01",
            ),
            ExternalSignal(
                source="FRED",
                series_id="DCOILWTICO",
                value_change=12.5,
                unit="usd_per_bbl",
                as_of_date="2026-06-15",
            ),
        ]
        result = normalize_fixture_pack_local(signals)
        self.assertEqual(result.provenance_label, "fixture")
        self.assertGreaterEqual(len(result.series_used), 2)
        self.assertGreaterEqual(len(result.event.shocks), 2)
        node_ids = {shock.nodeId for shock in result.event.shocks}
        self.assertIn("rates", node_ids)
        self.assertIn("energy", node_ids)
        self.assertTrue(result.scenario.view.causal_trace is not None)


if __name__ == "__main__":
    unittest.main()
