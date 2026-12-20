"""Registered-pack live refresh and latest-known-good compound scenario runs."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field

from .bea_client import BeaClientError, get_bea_api_key
from .bls_client import BlsClientError, get_bls_api_key
from .contracts import EconomicEvent, EconomicGraph, EventShock, ScenarioResult, SourceProvenance
from .data_contracts import RawSnapshotRecord
from .external_adapter import ExternalSignal, SignalNormalizationResult, normalize_signal
from .fred_client import FredClientError, get_fred_api_key
from .fred_replay import FredReplayError, FredSnapshotValidationError
from .freshness_monitor import (
    RegistryFreshnessReport,
    evaluate_registry_freshness,
    observation_dates_from_vintages,
)
from .ingestion_store import IngestionStore
from .live_ingestion import (
    UnregisteredLiveSeriesError,
    ingest_live_bea,
    ingest_live_bls,
    ingest_live_fred,
)
from .provider_replay import replay_registered_snapshot
from .sample_data import load_graph
from .scenario import run_scenario
from .snapshot_store import SnapshotStore, SnapshotStoreError
from .source_registry import SourceRegistry, load_source_registry

DEFAULT_DATA_ROOT = Path(__file__).resolve().parents[1] / "data"


class PackSeriesOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    provider: str
    series_id: str
    status: Literal["fetched", "quarantined", "skipped", "key_missing", "error"]
    detail: str


class PackRefreshReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    refreshed_at: str
    outcomes: list[PackSeriesOutcome]
    fetched_count: int = Field(ge=0)
    skipped_count: int = Field(ge=0)
    failed_count: int = Field(ge=0)
    freshness: RegistryFreshnessReport


class LkgRunResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event: EconomicEvent
    scenario: ScenarioResult
    series_used: list[str]
    series_missing: list[str]
    provenance_label: Literal["live", "fixture", "sample", "mixed"]


def _merge_shock(shocks: list[EventShock], shock: EventShock) -> list[EventShock]:
    existing = next((s for s in shocks if s.nodeId == shock.nodeId), None)
    if existing is None:
        return shocks + [shock]
    if abs(shock.shock) > abs(existing.shock):
        return [s for s in shocks if s.nodeId != shock.nodeId] + [shock]
    return shocks


def refresh_registered_pack(
    *,
    client: httpx.Client | None = None,
    data_root: Path = DEFAULT_DATA_ROOT,
    registry: SourceRegistry | None = None,
    graph: EconomicGraph | None = None,
) -> PackRefreshReport:
    """Walk enabled registry sources and refresh FRED/BEA/BLS through LKG ingest.

    Missing provider keys mark those series as key_missing without fabricating success.
    """
    resolved_registry = registry or load_source_registry()
    resolved_graph = graph or load_graph()
    outcomes: list[PackSeriesOutcome] = []
    fetched = 0
    skipped = 0
    failed = 0
    keys = {
        "FRED": get_fred_api_key(),
        "BEA": get_bea_api_key(),
        "BLS": get_bls_api_key(),
    }
    ingestors = {
        "FRED": ingest_live_fred,
        "BEA": ingest_live_bea,
        "BLS": ingest_live_bls,
    }

    for source in resolved_registry.sources:
        if not source.enabled:
            continue

        ingest_fn = ingestors.get(source.provider)
        if ingest_fn is None:
            outcomes.append(
                PackSeriesOutcome(
                    source_id=source.source_id,
                    provider=source.provider,
                    series_id=source.series_id,
                    status="skipped",
                    detail=(
                        f"{source.provider} live LKG ingest is not wired in this pack; "
                        "series remains fixture/unobserved until a provider adapter lands."
                    ),
                )
            )
            skipped += 1
            continue

        if keys.get(source.provider) is None:
            outcomes.append(
                PackSeriesOutcome(
                    source_id=source.source_id,
                    provider=source.provider,
                    series_id=source.series_id,
                    status="key_missing",
                    detail=f"{source.provider}_API_KEY is not configured on this backend.",
                )
            )
            failed += 1
            continue

        try:
            ingest_fn(
                source.series_id,
                client=client,
                data_root=data_root,
                registry=resolved_registry,
                graph=resolved_graph,
            )
            outcomes.append(
                PackSeriesOutcome(
                    source_id=source.source_id,
                    provider=source.provider,
                    series_id=source.series_id,
                    status="fetched",
                    detail=(
                        f"Live {source.provider} observation ingested and "
                        "latest-known-good promoted."
                    ),
                )
            )
            fetched += 1
        except FredSnapshotValidationError as exc:
            issue_codes = ", ".join(issue.code for issue in exc.issues)
            outcomes.append(
                PackSeriesOutcome(
                    source_id=source.source_id,
                    provider=source.provider,
                    series_id=source.series_id,
                    status="quarantined",
                    detail=f"Provider payload failed validation ({issue_codes}); LKG unchanged.",
                )
            )
            failed += 1
        except (
            UnregisteredLiveSeriesError,
            FredClientError,
            BeaClientError,
            BlsClientError,
            FredReplayError,
            SnapshotStoreError,
            OSError,
            ValueError,
        ) as exc:
            outcomes.append(
                PackSeriesOutcome(
                    source_id=source.source_id,
                    provider=source.provider,
                    series_id=source.series_id,
                    status="error",
                    detail=str(exc) or "Live ingest failed; LKG unchanged.",
                )
            )
            failed += 1

    freshness = evaluate_registry_freshness(
        registry=resolved_registry,
        eval_date=datetime.now(timezone.utc),
        custom_dates=observation_dates_from_vintages(data_root),
    )
    return PackRefreshReport(
        refreshed_at=datetime.now(timezone.utc).isoformat(),
        outcomes=outcomes,
        fetched_count=fetched,
        skipped_count=skipped,
        failed_count=failed,
        freshness=freshness,
    )


def _replay_lkg_normalization(
    source_id: str,
    *,
    data_root: Path,
    registry: SourceRegistry,
    graph: EconomicGraph,
) -> SignalNormalizationResult | None:
    store = IngestionStore(data_root / "manifests")
    latest = store.load_latest(source_id)
    if latest is None:
        return None
    manifest = store.load_manifest(latest)
    raw_store = SnapshotStore(data_root / "raw")
    raw_record = RawSnapshotRecord(
        source_id=manifest.source_id,
        retrieved_at=manifest.retrieved_at,
        adapter_version=manifest.adapter_version,
        checksum=manifest.raw_snapshot_checksum,
        relative_path=manifest.raw_snapshot_path,
    )
    raw_store.read(raw_record.relative_path, raw_record.checksum)
    replay = replay_registered_snapshot(
        store=raw_store,
        raw_record=raw_record,
        registry=registry,
        graph=graph,
        now=datetime.now(timezone.utc),
    )
    return replay.normalization


def run_from_latest_known_good(
    *,
    data_root: Path = DEFAULT_DATA_ROOT,
    registry: SourceRegistry | None = None,
    graph: EconomicGraph | None = None,
) -> LkgRunResult:
    """Build one compound event from LKG registered-pack normalizations and run the engine."""
    resolved_registry = registry or load_source_registry()
    resolved_graph = graph or load_graph()
    shocks: list[EventShock] = []
    provenances: list[SourceProvenance] = []
    series_used: list[str] = []
    series_missing: list[str] = []

    for source in resolved_registry.sources:
        if not source.enabled:
            continue
        if source.provider not in {"FRED", "BEA", "BLS"}:
            series_missing.append(source.series_id)
            continue
        try:
            normalization = _replay_lkg_normalization(
                source.source_id,
                data_root=data_root,
                registry=resolved_registry,
                graph=resolved_graph,
            )
        except (SnapshotStoreError, FredReplayError, OSError, ValueError):
            series_missing.append(source.series_id)
            continue

        if normalization is None or not normalization.matched:
            series_missing.append(source.series_id)
            continue

        for shock in normalization.event.shocks:
            shocks = _merge_shock(shocks, shock)
        provenances.extend(normalization.event.source_provenance)
        series_used.append(source.series_id)

    if not shocks:
        raise ValueError(
            "No latest-known-good observations are available to run. "
            "Refresh the registered pack first."
        )

    event = EconomicEvent(
        id="live-pack-lkg-v0",
        label="Latest-known-good registered pack",
        origin="external_signal",
        summary=(
            "Compound macro stress from latest-known-good registered-pack observations "
            f"({len(series_used)} series)."
        ),
        description=(
            "Built by replaying immutable latest-known-good FRED, BEA, and BLS snapshots "
            "through the existing normalizer. Unusable series are listed as missing. "
            "Not market-action guidance."
        ),
        shocks=shocks,
        confidence=0.75,
        source_provenance=provenances,
    )
    scenario = run_scenario(resolved_graph, event)
    return LkgRunResult(
        event=event,
        scenario=scenario,
        series_used=series_used,
        series_missing=series_missing,
        provenance_label="live",
    )


def normalize_fixture_pack_local(
    signals: list[ExternalSignal],
) -> LkgRunResult:
    """Offline compound run from static fixture signals (Local fallback parity)."""
    graph = load_graph()
    shocks: list[EventShock] = []
    provenances: list[SourceProvenance] = []
    series_used: list[str] = []

    for signal in signals:
        normalization = normalize_signal(signal)
        if not normalization.matched:
            continue
        for shock in normalization.event.shocks:
            shocks = _merge_shock(shocks, shock)
        provenances.extend(normalization.event.source_provenance)
        series_used.append(signal.series_id)

    event = EconomicEvent(
        id="fixture-pack-v0",
        label="Fixture registered pack",
        origin="external_signal",
        summary=f"Compound macro stress from static fixture signals ({len(series_used)} series).",
        description=(
            "Offline fixture pack only. No live network call was made. "
            "Not market-action guidance."
        ),
        shocks=shocks,
        confidence=0.6,
        source_provenance=provenances,
    )
    scenario = run_scenario(graph, event)
    return LkgRunResult(
        event=event,
        scenario=scenario,
        series_used=series_used,
        series_missing=[],
        provenance_label="fixture",
    )
