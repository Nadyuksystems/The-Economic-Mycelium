import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import httpx

from backend.data_contracts import RawSnapshotRecord
from backend.fred_client import FRED_API_KEY_ENV_VAR, FredClientError
from backend.fred_replay import (
    FredReplayError,
    FredSnapshotValidationError,
    UnknownSourceError,
    replay_fred_snapshot,
)
from backend.ingestion_store import IngestionStore
from backend.live_ingestion import UnregisteredLiveSeriesError, ingest_live_fred
from backend.sample_data import load_graph
from backend.snapshot_store import (
    SnapshotIntegrityError,
    SnapshotStore,
    SnapshotStoreError,
)
from backend.source_registry import find_source, load_source_registry

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRED_FIXTURE_ROOT = PROJECT_ROOT / "backend" / "fixtures" / "fred_raw"
RETRIEVED_AT = datetime(2026, 6, 16, 12, 0, tzinfo=timezone.utc)
REPLAY_CLOCK = datetime(2026, 6, 20, 12, 0, tzinfo=timezone.utc)


def _fixture_payload(series_id: str) -> dict:
    return json.loads(
        (FRED_FIXTURE_ROOT / f"{series_id}.json").read_text(encoding="utf-8")
    )


def _mock_fred_client(payload: dict, status_code: int = 200) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=payload)

    return httpx.Client(transport=httpx.MockTransport(handler))


class DataReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = SnapshotStore(Path(self.temp_dir.name))
        self.registry = load_source_registry()
        self.graph = load_graph()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _write_fixture(self, source_id: str, series_id: str) -> RawSnapshotRecord:
        return self.store.write(
            source_id=source_id,
            adapter_version="fred-observations-v1",
            retrieved_at=RETRIEVED_AT,
            payload=_fixture_payload(series_id),
        )

    def test_registry_contains_the_reviewed_series(self):
        self.assertEqual(self.registry.registry_version, "v1")
        self.assertEqual(
            [source.series_id for source in self.registry.sources],
            [
                "FEDFUNDS",
                "DCOILWTICO",
                "MORTGAGE30US",
                "T10Y2Y",
                "CPIAUCSL",
                "UNRATE",
                "BAMLH0A0HYM2",
                "GDP",
                "PCE",
                "PPIACO",
                "ECI",
                "CES0000000001",
            ],
        )
        self.assertIsNotNone(find_source(self.registry, "FRED", "FEDFUNDS"))
        self.assertIsNotNone(find_source(self.registry, "BEA", "GDP"))
        self.assertIsNotNone(find_source(self.registry, "BLS", "PPIACO"))
        self.assertIsNone(find_source(self.registry, "FRED", "UNKNOWN_SERIES"))

    def test_snapshot_write_is_canonical_immutable_and_idempotent(self):
        payload = _fixture_payload("FEDFUNDS")
        first = self._write_fixture("fred-fedfunds", "FEDFUNDS")
        second = self.store.write(
            source_id="fred-fedfunds",
            adapter_version="fred-observations-v1",
            retrieved_at=RETRIEVED_AT,
            payload=dict(reversed(list(payload.items()))),
        )

        self.assertEqual(first, second)
        self.assertEqual(
            self.store.read(first.relative_path, first.checksum),
            payload,
        )
        self.assertEqual(len(list(Path(self.temp_dir.name).rglob("*.json"))), 1)

    def test_invalid_snapshot_does_not_replace_known_good_snapshot(self):
        good = self._write_fixture("fred-fedfunds", "FEDFUNDS")
        good_content = (
            Path(self.temp_dir.name) / good.relative_path
        ).read_bytes()

        with self.assertRaises(SnapshotStoreError):
            self.store.write(
                source_id="fred-fedfunds",
                adapter_version="fred-observations-v1",
                retrieved_at=RETRIEVED_AT,
                payload={"observations": [{"value": float("nan")}]},
            )

        self.assertEqual(
            (Path(self.temp_dir.name) / good.relative_path).read_bytes(),
            good_content,
        )

    def test_snapshot_checksum_mismatch_blocks_replay(self):
        raw = self._write_fixture("fred-fedfunds", "FEDFUNDS")
        target = Path(self.temp_dir.name) / raw.relative_path
        target.write_text('{"tampered":true}\n', encoding="utf-8")

        with self.assertRaises(SnapshotIntegrityError):
            replay_fred_snapshot(
                store=self.store,
                raw_record=raw,
                registry=self.registry,
                graph=self.graph,
                now=REPLAY_CLOCK,
            )

    def test_snapshot_path_escape_is_blocked(self):
        with self.assertRaises(SnapshotStoreError):
            self.store.read("../outside.json", "0" * 64)

    def test_fedfunds_fixture_replays_to_existing_signal_event_and_trace(self):
        raw = self._write_fixture("fred-fedfunds", "FEDFUNDS")
        result = replay_fred_snapshot(
            store=self.store,
            raw_record=raw,
            registry=self.registry,
            graph=self.graph,
            now=REPLAY_CLOCK,
        )

        self.assertEqual(result.signal.series_id, "FEDFUNDS")
        self.assertEqual(result.signal.value_change, 1.0)
        self.assertEqual(result.signal.unit, "pct_points")
        self.assertEqual(result.event.shocks[0].nodeId, "rates")
        self.assertEqual(result.event.shocks[0].shock, 0.5)
        self.assertTrue(
            result.scenario.view.causal_trace.material_downstream_propagation
        )
        self.assertEqual(result.manifest.validation_status, "valid")
        self.assertEqual(
            result.observations[0].vintage_date.isoformat(),
            "2026-06-15",
        )
        self.assertEqual(
            result.manifest.raw_snapshot_checksum,
            raw.checksum,
        )

    def test_oil_fixture_replays_through_same_provider_neutral_contracts(self):
        raw = self._write_fixture("fred-dcoilwtico", "DCOILWTICO")
        result = replay_fred_snapshot(
            store=self.store,
            raw_record=raw,
            registry=self.registry,
            graph=self.graph,
            now=REPLAY_CLOCK,
        )

        self.assertEqual(result.signal.value_change, 12.5)
        self.assertEqual(result.event.shocks[0].nodeId, "energy")
        self.assertEqual(result.event.shocks[0].shock, 0.25)
        self.assertEqual(
            {observation.frequency for observation in result.observations},
            {"daily"},
        )

    def test_repeated_offline_replay_has_identical_event_and_trace_checksums(self):
        raw = self._write_fixture("fred-fedfunds", "FEDFUNDS")

        first = replay_fred_snapshot(
            store=self.store,
            raw_record=raw,
            registry=self.registry,
            graph=self.graph,
            now=REPLAY_CLOCK,
        )
        second = replay_fred_snapshot(
            store=self.store,
            raw_record=raw,
            registry=self.registry,
            graph=self.graph,
            now=REPLAY_CLOCK,
        )

        self.assertEqual(first.signal, second.signal)
        self.assertEqual(first.event_checksum, second.event_checksum)
        self.assertEqual(
            first.causal_trace_checksum,
            second.causal_trace_checksum,
        )
        self.assertEqual(first.manifest, second.manifest)

    def test_stale_observation_is_preserved_as_warning_not_currentized(self):
        raw = self._write_fixture("fred-fedfunds", "FEDFUNDS")
        stale_clock = datetime(2026, 8, 1, 12, 0, tzinfo=timezone.utc)

        result = replay_fred_snapshot(
            store=self.store,
            raw_record=raw,
            registry=self.registry,
            graph=self.graph,
            now=stale_clock,
        )

        self.assertEqual(result.manifest.validation_status, "warning")
        self.assertEqual(
            [issue.code for issue in result.manifest.validation_issues],
            ["stale_observation"],
        )
        self.assertEqual(result.signal.as_of_date, "2026-06-01")

    def test_missing_value_and_insufficient_history_are_errors(self):
        payload = _fixture_payload("FEDFUNDS")
        payload["observations"][0]["value"] = "."
        raw = self.store.write(
            source_id="fred-fedfunds",
            adapter_version="fred-observations-v1",
            retrieved_at=RETRIEVED_AT,
            payload=payload,
        )

        with self.assertRaises(FredSnapshotValidationError) as ctx:
            replay_fred_snapshot(
                store=self.store,
                raw_record=raw,
                registry=self.registry,
                graph=self.graph,
                now=REPLAY_CLOCK,
            )

        self.assertEqual(
            {issue.code for issue in ctx.exception.issues},
            {"missing_value", "insufficient_observations"},
        )

    def test_duplicate_observation_date_is_an_error(self):
        payload = _fixture_payload("FEDFUNDS")
        payload["observations"][1]["date"] = payload["observations"][0]["date"]
        raw = self.store.write(
            source_id="fred-fedfunds",
            adapter_version="fred-observations-v1",
            retrieved_at=RETRIEVED_AT,
            payload=payload,
        )

        with self.assertRaises(FredSnapshotValidationError) as ctx:
            replay_fred_snapshot(
                store=self.store,
                raw_record=raw,
                registry=self.registry,
                graph=self.graph,
                now=REPLAY_CLOCK,
            )

        self.assertIn(
            "duplicate_observation",
            {issue.code for issue in ctx.exception.issues},
        )

    def test_malformed_payload_is_quarantined_before_normalization(self):
        raw = self.store.write(
            source_id="fred-fedfunds",
            adapter_version="fred-observations-v1",
            retrieved_at=RETRIEVED_AT,
            payload={"unexpected": []},
        )

        with self.assertRaises(FredSnapshotValidationError) as ctx:
            replay_fred_snapshot(
                store=self.store,
                raw_record=raw,
                registry=self.registry,
                graph=self.graph,
                now=REPLAY_CLOCK,
            )

        self.assertEqual(
            [issue.code for issue in ctx.exception.issues],
            ["missing_observations"],
        )

    def test_future_observation_is_blocked(self):
        payload = _fixture_payload("FEDFUNDS")
        payload["observations"][0]["date"] = "2026-06-21"
        raw = self.store.write(
            source_id="fred-fedfunds",
            adapter_version="fred-observations-v1",
            retrieved_at=RETRIEVED_AT,
            payload=payload,
        )

        with self.assertRaises(FredSnapshotValidationError) as ctx:
            replay_fred_snapshot(
                store=self.store,
                raw_record=raw,
                registry=self.registry,
                graph=self.graph,
                now=REPLAY_CLOCK,
            )

        self.assertIn(
            "future_observation",
            {issue.code for issue in ctx.exception.issues},
        )

    def test_unregistered_source_is_blocked_before_normalization(self):
        raw = self.store.write(
            source_id="fred-unknown",
            adapter_version="fred-observations-v1",
            retrieved_at=RETRIEVED_AT,
            payload=_fixture_payload("FEDFUNDS"),
        )

        with self.assertRaises(UnknownSourceError):
            replay_fred_snapshot(
                store=self.store,
                raw_record=raw,
                registry=self.registry,
                graph=self.graph,
                now=REPLAY_CLOCK,
            )

    def test_registry_rule_version_mismatch_blocks_replay(self):
        raw = self._write_fixture("fred-fedfunds", "FEDFUNDS")
        sources = [
            source.model_copy(
                update={"normalization_rule_id": "unexpected-rule-v1"}
            )
            if source.source_id == "fred-fedfunds"
            else source
            for source in self.registry.sources
        ]
        mismatched_registry = self.registry.model_copy(update={"sources": sources})

        with self.assertRaises(FredReplayError) as ctx:
            replay_fred_snapshot(
                store=self.store,
                raw_record=raw,
                registry=mismatched_registry,
                graph=self.graph,
                now=REPLAY_CLOCK,
            )

        self.assertIn("does not match implemented rule", str(ctx.exception))

    def test_live_ingestion_persists_manifest_and_promotes_latest_good(self):
        data_root = Path(self.temp_dir.name) / "live-data"
        secret = "secret-key-must-not-be-persisted"

        with patch.dict(os.environ, {FRED_API_KEY_ENV_VAR: secret}):
            result = ingest_live_fred(
                "FEDFUNDS",
                client=_mock_fred_client(_fixture_payload("FEDFUNDS")),
                data_root=data_root,
                retrieved_at=RETRIEVED_AT,
                registry=self.registry,
                graph=self.graph,
            )

        manifest_store = IngestionStore(data_root / "manifests")
        latest = manifest_store.load_latest("fred-fedfunds")
        self.assertIsNotNone(latest)
        self.assertEqual(latest, result.latest_good)
        manifest = manifest_store.load_manifest(latest)
        self.assertEqual(manifest, result.replay.manifest)
        self.assertEqual(
            manifest.event_checksum,
            result.replay.event_checksum,
        )
        self.assertEqual(
            manifest.causal_trace_checksum,
            result.replay.causal_trace_checksum,
        )
        raw_path = data_root / "raw" / manifest.raw_snapshot_path
        self.assertTrue(raw_path.is_file())

        persisted_text = "\n".join(
            path.read_text(encoding="utf-8")
            for path in data_root.rglob("*.json")
        )
        self.assertNotIn(secret, persisted_text)
        self.assertNotIn("api_key", persisted_text)

    def test_malformed_live_payload_is_quarantined_without_replacing_latest_good(self):
        data_root = Path(self.temp_dir.name) / "live-data"
        with patch.dict(os.environ, {FRED_API_KEY_ENV_VAR: "test-key"}):
            first = ingest_live_fred(
                "FEDFUNDS",
                client=_mock_fred_client(_fixture_payload("FEDFUNDS")),
                data_root=data_root,
                retrieved_at=RETRIEVED_AT,
                registry=self.registry,
                graph=self.graph,
            )

        latest_path = (
            data_root
            / "manifests"
            / "latest-good"
            / "fred-fedfunds.json"
        )
        pointer_before = latest_path.read_bytes()

        with patch.dict(os.environ, {FRED_API_KEY_ENV_VAR: "test-key"}):
            with self.assertRaises(FredSnapshotValidationError):
                ingest_live_fred(
                    "FEDFUNDS",
                    client=_mock_fred_client({"unexpected": []}),
                    data_root=data_root,
                    retrieved_at=RETRIEVED_AT + timedelta(minutes=1),
                    registry=self.registry,
                    graph=self.graph,
                )

        self.assertEqual(latest_path.read_bytes(), pointer_before)
        latest = IngestionStore(data_root / "manifests").load_latest(
            "fred-fedfunds"
        )
        self.assertEqual(latest, first.latest_good)
        self.assertEqual(len(list((data_root / "raw").rglob("*.json"))), 2)
        self.assertEqual(
            len(list((data_root / "manifests" / "ingestion").rglob("*.json"))),
            1,
        )

    def test_failed_live_fetch_writes_no_snapshot_or_latest_good_pointer(self):
        data_root = Path(self.temp_dir.name) / "live-data"
        with patch.dict(os.environ, {FRED_API_KEY_ENV_VAR: "test-key"}):
            with self.assertRaises(FredClientError):
                ingest_live_fred(
                    "FEDFUNDS",
                    client=_mock_fred_client({}, status_code=502),
                    data_root=data_root,
                    retrieved_at=RETRIEVED_AT,
                    registry=self.registry,
                    graph=self.graph,
                )

        self.assertFalse((data_root / "raw").exists())
        self.assertFalse((data_root / "manifests").exists())

    def test_failed_latest_good_promotion_preserves_previous_pointer(self):
        data_root = Path(self.temp_dir.name) / "live-data"
        with patch.dict(os.environ, {FRED_API_KEY_ENV_VAR: "test-key"}):
            first = ingest_live_fred(
                "FEDFUNDS",
                client=_mock_fred_client(_fixture_payload("FEDFUNDS")),
                data_root=data_root,
                retrieved_at=RETRIEVED_AT,
                registry=self.registry,
                graph=self.graph,
            )

        latest_path = (
            data_root
            / "manifests"
            / "latest-good"
            / "fred-fedfunds.json"
        )
        pointer_before = latest_path.read_bytes()
        changed_payload = _fixture_payload("FEDFUNDS")
        changed_payload["observations"][0]["value"] = "5.75"

        with patch.dict(os.environ, {FRED_API_KEY_ENV_VAR: "test-key"}):
            with patch(
                "backend.ingestion_store.IngestionStore._replace_atomic",
                side_effect=OSError("simulated promotion failure"),
            ):
                with self.assertRaises(OSError):
                    ingest_live_fred(
                        "FEDFUNDS",
                        client=_mock_fred_client(changed_payload),
                        data_root=data_root,
                        retrieved_at=RETRIEVED_AT + timedelta(minutes=1),
                        registry=self.registry,
                        graph=self.graph,
                    )

        self.assertEqual(latest_path.read_bytes(), pointer_before)
        latest = IngestionStore(data_root / "manifests").load_latest(
            "fred-fedfunds"
        )
        self.assertEqual(latest, first.latest_good)

    def test_unregistered_live_series_is_rejected_before_network_call(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.fail("Unregistered series must be rejected before any request.")

        client = httpx.Client(transport=httpx.MockTransport(handler))
        with self.assertRaises(UnregisteredLiveSeriesError):
            ingest_live_fred(
                "UNKNOWN_SERIES",
                client=client,
                data_root=Path(self.temp_dir.name) / "live-data",
                retrieved_at=RETRIEVED_AT,
                registry=self.registry,
                graph=self.graph,
            )


if __name__ == "__main__":
    unittest.main()
