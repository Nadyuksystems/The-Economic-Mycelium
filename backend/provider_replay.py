"""BEA/BLS snapshot replay into the same LKG observation + normalize path as FRED."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from .contracts import EconomicGraph
from .data_contracts import (
    IngestionManifest,
    ObservationRecord,
    RawSnapshotRecord,
    SourceDefinition,
    SourceRegistry,
    ValidationIssue,
)
from .external_adapter import ExternalSignal, get_signal_rule, normalize_signal
from .fred_replay import (
    FredReplayError,
    FredReplayResult,
    FredSnapshotValidationError,
    UnknownSourceError,
    replay_fred_snapshot,
)
from .scenario import run_scenario
from .snapshot_store import SnapshotStore, canonical_json_bytes, sha256_bytes
from .source_registry import find_source_by_id

BEA_ADAPTER_VERSION = "bea-observations-v1"
BLS_ADAPTER_VERSION = "bls-observations-v1"


def _validation_status(issues: list[ValidationIssue]) -> str:
    severities = {issue.severity for issue in issues}
    if "error" in severities:
        return "error"
    if "warning" in severities:
        return "warning"
    return "valid"


def parse_bea_time_period(value: str) -> date:
    if len(value) < 6:
        raise ValueError("BEA TimePeriod is too short")
    year = int(value[:4])
    marker = value[4]
    rest = int(value[5:])
    if marker == "Q":
        if rest not in (1, 2, 3, 4):
            raise ValueError("BEA quarter must be 1-4")
        return date(year, (rest - 1) * 3 + 1, 1)
    if marker == "M":
        return date(year, rest, 1)
    raise ValueError("BEA TimePeriod must be YYYYQn or YYYYMnn")


def parse_bls_year_period(year: str, period: str) -> date:
    y = int(year)
    if period.startswith("M"):
        return date(y, int(period[1:]), 1)
    if period.startswith("Q"):
        quarter = int(period[1:])
        if quarter not in (1, 2, 3, 4):
            raise ValueError("BLS quarter must be 1-4")
        return date(y, (quarter - 1) * 3 + 1, 1)
    raise ValueError("BLS period must be Mnn or Qnn")


def _source_for_provider(
    registry: SourceRegistry,
    raw_record: RawSnapshotRecord,
    expected_provider: str,
) -> SourceDefinition:
    source = find_source_by_id(registry, raw_record.source_id)
    if source is None:
        raise UnknownSourceError(
            f"source_id '{raw_record.source_id}' is not enabled in registry "
            f"'{registry.registry_version}'"
        )
    if source.provider != expected_provider:
        raise UnknownSourceError(
            f"source_id '{raw_record.source_id}' is not a {expected_provider} source"
        )
    if source.adapter_id != raw_record.adapter_version:
        raise FredReplayError(
            f"snapshot adapter '{raw_record.adapter_version}' does not match "
            f"registry adapter '{source.adapter_id}'"
        )
    return source


def _apply_freshness_and_build(
    *,
    parsed: list[tuple[date, float]],
    issues: list[ValidationIssue],
    source: SourceDefinition,
    raw_record: RawSnapshotRecord,
    now: datetime,
) -> tuple[list[ObservationRecord], list[ValidationIssue]]:
    if len(parsed) < 2:
        issues.append(
            ValidationIssue(
                severity="error",
                code="insufficient_observations",
                message="At least two valid observations are required for replay.",
            )
        )

    parsed.sort(key=lambda item: item[0], reverse=True)
    if parsed and parsed[0][0] > now.date():
        issues.append(
            ValidationIssue(
                severity="error",
                code="future_observation",
                message="Latest observation date is after the replay clock.",
            )
        )
    if parsed and not any(issue.severity == "error" for issue in issues):
        age_days = (now.date() - parsed[0][0]).days
        if age_days > source.freshness_policy.max_age_days:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="stale_observation",
                    message=(
                        f"Latest observation is {age_days} days old; source policy "
                        f"allows {source.freshness_policy.max_age_days} days."
                    ),
                )
            )

    if any(issue.severity == "error" for issue in issues):
        raise FredSnapshotValidationError(issues)

    status = _validation_status(issues)
    observations = [
        ObservationRecord(
            observation_id=f"{source.source_id}-{observation_date.isoformat()}",
            source_id=source.source_id,
            series_id=source.series_id,
            observation_date=observation_date,
            retrieved_at=raw_record.retrieved_at,
            vintage_date=None,
            value=value,
            unit=source.native_unit,
            frequency=source.native_frequency,
            revision_status="unknown",
            raw_snapshot_checksum=raw_record.checksum,
            adapter_version=raw_record.adapter_version,
            validation_status=status,
            validation_issues=issues,
        )
        for observation_date, value in parsed
    ]
    return observations, issues


def observations_from_bea_payload(
    *,
    payload: Any,
    source: SourceDefinition,
    raw_record: RawSnapshotRecord,
    now: datetime,
) -> tuple[list[ObservationRecord], list[ValidationIssue]]:
    issues: list[ValidationIssue] = []
    if not isinstance(payload, dict):
        raise FredSnapshotValidationError(
            [
                ValidationIssue(
                    severity="error",
                    code="invalid_payload",
                    message="BEA snapshot root must be an object.",
                )
            ]
        )
    data = payload.get("BEAAPI", {}).get("Results", {}).get("Data")
    if not isinstance(data, list):
        raise FredSnapshotValidationError(
            [
                ValidationIssue(
                    severity="error",
                    code="missing_observations",
                    message="BEA snapshot must contain Results.Data.",
                )
            ]
        )

    parsed: list[tuple[date, float]] = []
    seen: set[date] = set()
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="invalid_observation",
                    message=f"BEA observation {index} is not an object.",
                )
            )
            continue
        try:
            observation_date = parse_bea_time_period(str(item["TimePeriod"]))
            value = float(str(item["DataValue"]).replace(",", ""))
        except (KeyError, TypeError, ValueError):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="invalid_observation",
                    message=f"BEA observation {index} is not a usable TimePeriod/DataValue.",
                )
            )
            continue
        if observation_date in seen:
            continue
        seen.add(observation_date)
        parsed.append((observation_date, value))

    return _apply_freshness_and_build(
        parsed=parsed,
        issues=issues,
        source=source,
        raw_record=raw_record,
        now=now,
    )


def observations_from_bls_payload(
    *,
    payload: Any,
    source: SourceDefinition,
    raw_record: RawSnapshotRecord,
    now: datetime,
) -> tuple[list[ObservationRecord], list[ValidationIssue]]:
    issues: list[ValidationIssue] = []
    if not isinstance(payload, dict):
        raise FredSnapshotValidationError(
            [
                ValidationIssue(
                    severity="error",
                    code="invalid_payload",
                    message="BLS snapshot root must be an object.",
                )
            ]
        )
    series_list = payload.get("Results", {}).get("series")
    if not isinstance(series_list, list) or not series_list:
        raise FredSnapshotValidationError(
            [
                ValidationIssue(
                    severity="error",
                    code="missing_observations",
                    message="BLS snapshot must contain Results.series.",
                )
            ]
        )
    series_data = series_list[0].get("data") if isinstance(series_list[0], dict) else None
    if not isinstance(series_data, list):
        raise FredSnapshotValidationError(
            [
                ValidationIssue(
                    severity="error",
                    code="missing_observations",
                    message="BLS series must contain a data list.",
                )
            ]
        )

    parsed: list[tuple[date, float]] = []
    seen: set[date] = set()
    for index, item in enumerate(series_data):
        if not isinstance(item, dict):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="invalid_observation",
                    message=f"BLS observation {index} is not an object.",
                )
            )
            continue
        try:
            observation_date = parse_bls_year_period(str(item["year"]), str(item["period"]))
            value = float(item["value"])
        except (KeyError, TypeError, ValueError):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="invalid_observation",
                    message=f"BLS observation {index} is not a usable year/period/value.",
                )
            )
            continue
        if observation_date in seen:
            continue
        seen.add(observation_date)
        parsed.append((observation_date, value))

    return _apply_freshness_and_build(
        parsed=parsed,
        issues=issues,
        source=source,
        raw_record=raw_record,
        now=now,
    )


def _finish_replay(
    *,
    store: SnapshotStore,
    raw_record: RawSnapshotRecord,
    registry: SourceRegistry,
    graph: EconomicGraph,
    source: SourceDefinition,
    observations: list[ObservationRecord],
    issues: list[ValidationIssue],
) -> FredReplayResult:
    signal_rule = get_signal_rule(source.series_id)
    if signal_rule is None:
        raise FredReplayError(
            f"registered series '{source.series_id}' has no normalization rule"
        )
    if signal_rule["rule_id"] != source.normalization_rule_id:
        raise FredReplayError(
            f"registry rule '{source.normalization_rule_id}' does not match "
            f"implemented rule '{signal_rule['rule_id']}'"
        )
    latest, previous = observations[0], observations[1]
    signal = ExternalSignal(
        source=source.provider,
        series_id=source.series_id,
        value_change=latest.value - previous.value,
        unit=source.native_unit,
        as_of_date=latest.observation_date.isoformat(),
    )
    normalization = normalize_signal(signal)
    if not normalization.matched:
        raise FredReplayError(
            f"registered series '{source.series_id}' failed normalization"
        )
    scenario = run_scenario(graph, normalization.event)
    event_checksum = sha256_bytes(
        canonical_json_bytes(normalization.event.model_dump(mode="json"))
    )
    causal_trace_checksum = sha256_bytes(
        canonical_json_bytes(scenario.view.causal_trace.model_dump(mode="json"))
    )
    status = _validation_status(issues)
    manifest = IngestionManifest(
        ingestion_id=(
            f"{source.source_id}-"
            f"{raw_record.retrieved_at.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
        ),
        source_id=source.source_id,
        registry_version=registry.registry_version,
        adapter_version=raw_record.adapter_version,
        retrieved_at=raw_record.retrieved_at,
        raw_snapshot_checksum=raw_record.checksum,
        raw_snapshot_path=raw_record.relative_path,
        observation_ids=[observation.observation_id for observation in observations],
        event_checksum=event_checksum,
        causal_trace_checksum=causal_trace_checksum,
        validation_status=status,
        validation_issues=issues,
    )
    return FredReplayResult(
        observations=observations,
        signal=signal,
        normalization=normalization,
        event=normalization.event,
        scenario=scenario,
        manifest=manifest,
        event_checksum=event_checksum,
        causal_trace_checksum=causal_trace_checksum,
    )


def replay_bea_snapshot(
    *,
    store: SnapshotStore,
    raw_record: RawSnapshotRecord,
    registry: SourceRegistry,
    graph: EconomicGraph,
    now: datetime | None = None,
) -> FredReplayResult:
    source = _source_for_provider(registry, raw_record, "BEA")
    payload = store.read(raw_record.relative_path, raw_record.checksum)
    replay_clock = now or datetime.now(timezone.utc)
    if replay_clock.tzinfo is None or replay_clock.utcoffset() is None:
        raise FredReplayError("replay clock must be timezone-aware")
    observations, issues = observations_from_bea_payload(
        payload=payload,
        source=source,
        raw_record=raw_record,
        now=replay_clock,
    )
    return _finish_replay(
        store=store,
        raw_record=raw_record,
        registry=registry,
        graph=graph,
        source=source,
        observations=observations,
        issues=issues,
    )


def replay_bls_snapshot(
    *,
    store: SnapshotStore,
    raw_record: RawSnapshotRecord,
    registry: SourceRegistry,
    graph: EconomicGraph,
    now: datetime | None = None,
) -> FredReplayResult:
    source = _source_for_provider(registry, raw_record, "BLS")
    payload = store.read(raw_record.relative_path, raw_record.checksum)
    replay_clock = now or datetime.now(timezone.utc)
    if replay_clock.tzinfo is None or replay_clock.utcoffset() is None:
        raise FredReplayError("replay clock must be timezone-aware")
    observations, issues = observations_from_bls_payload(
        payload=payload,
        source=source,
        raw_record=raw_record,
        now=replay_clock,
    )
    return _finish_replay(
        store=store,
        raw_record=raw_record,
        registry=registry,
        graph=graph,
        source=source,
        observations=observations,
        issues=issues,
    )


def replay_registered_snapshot(
    *,
    store: SnapshotStore,
    raw_record: RawSnapshotRecord,
    registry: SourceRegistry,
    graph: EconomicGraph,
    now: datetime | None = None,
) -> FredReplayResult:
    source = find_source_by_id(registry, raw_record.source_id)
    if source is None:
        raise UnknownSourceError(
            f"source_id '{raw_record.source_id}' is not enabled in registry "
            f"'{registry.registry_version}'"
        )
    if source.provider == "FRED":
        return replay_fred_snapshot(
            store=store,
            raw_record=raw_record,
            registry=registry,
            graph=graph,
            now=now,
        )
    if source.provider == "BEA":
        return replay_bea_snapshot(
            store=store,
            raw_record=raw_record,
            registry=registry,
            graph=graph,
            now=now,
        )
    if source.provider == "BLS":
        return replay_bls_snapshot(
            store=store,
            raw_record=raw_record,
            registry=registry,
            graph=graph,
            now=now,
        )
    raise UnknownSourceError(
        f"source_id '{raw_record.source_id}' has no LKG replay path"
    )
