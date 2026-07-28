from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict

from .contracts import EconomicGraph
from .data_contracts import LatestGoodRecord, SourceRegistry
from .fred_client import fetch_observation_payload
from .fred_replay import FRED_ADAPTER_VERSION, FredReplayResult, replay_fred_snapshot
from .ingestion_store import IngestionStore
from .sample_data import load_graph
from .snapshot_store import SnapshotStore
from .source_registry import find_source, load_source_registry
from .vintage_store import VintageStore

DEFAULT_DATA_ROOT = Path(__file__).resolve().parents[1] / "data"


class UnregisteredLiveSeriesError(ValueError):
    pass


class LiveFredIngestionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    replay: FredReplayResult
    latest_good: LatestGoodRecord


def ingest_live_fred(
    series_id: str,
    *,
    client: httpx.Client | None = None,
    data_root: Path = DEFAULT_DATA_ROOT,
    retrieved_at: datetime | None = None,
    registry: SourceRegistry | None = None,
    graph: EconomicGraph | None = None,
) -> LiveFredIngestionResult:
    resolved_registry = registry or load_source_registry()
    source = find_source(resolved_registry, "FRED", series_id)
    if source is None:
        raise UnregisteredLiveSeriesError(
            f"FRED series '{series_id}' is not enabled in the V1 source registry."
        )

    payload = fetch_observation_payload(series_id, client=client)
    resolved_retrieved_at = retrieved_at or datetime.now(timezone.utc)
    if (
        resolved_retrieved_at.tzinfo is None
        or resolved_retrieved_at.utcoffset() is None
    ):
        raise ValueError("retrieved_at must be timezone-aware")

    raw_store = SnapshotStore(data_root / "raw")
    raw_record = raw_store.write(
        source_id=source.source_id,
        adapter_version=FRED_ADAPTER_VERSION,
        retrieved_at=resolved_retrieved_at,
        payload=payload,
    )
    replay = replay_fred_snapshot(
        store=raw_store,
        raw_record=raw_record,
        registry=resolved_registry,
        graph=graph or load_graph(),
        now=resolved_retrieved_at,
    )
    latest_good = IngestionStore(data_root / "manifests").persist_and_promote(
        replay.manifest,
        promoted_at=resolved_retrieved_at,
    )

    v_store = VintageStore(data_root / "db" / "mycelium_vintages.db")
    v_store.seed_from_registry()
    v_store.save_raw_snapshot(
        series_id=source.series_id,
        provider=source.provider,
        payload_json=json.dumps(payload),
        payload_hash=raw_record.checksum,
        retrieved_at=resolved_retrieved_at.isoformat(),
    )
    v_store.save_observations(
        series_id=source.series_id,
        observations=[
            {"date": obs.observation_date.isoformat(), "value": obs.value}
            for obs in replay.observations
        ],
        raw_snapshot_hash=raw_record.checksum,
        vintage_date=resolved_retrieved_at.date().isoformat(),
    )
    v_store.save_manifest(
        manifest_id=replay.manifest.ingestion_id,
        series_id=source.series_id,
        raw_payload_hash=raw_record.checksum,
        event_hash=replay.event_checksum,
        causal_trace_hash=replay.causal_trace_checksum,
        ingested_at=resolved_retrieved_at.isoformat(),
    )

    return LiveFredIngestionResult(replay=replay, latest_good=latest_good)

