from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict

from .contracts import EconomicGraph, EconomicEvent, ScenarioResult
from .data_contracts import (
    IngestionManifest,
    ObservationRecord,
    RawSnapshotRecord,
    SourceDefinition,
    SourceRegistry,
    ValidationIssue,
)
from .external_adapter import (
    ExternalSignal,
    SignalNormalizationResult,
    get_signal_rule,
    normalize_signal,
)
from .scenario import run_scenario
from .snapshot_store import SnapshotStore, canonical_json_bytes, sha256_bytes
from .source_registry import find_source_by_id

FRED_ADAPTER_VERSION = "fred-observations-v1"
MISSING_FRED_VALUE = "."


class FredReplayError(RuntimeError):
    pass


class UnknownSourceError(FredReplayError):
    pass


class FredSnapshotValidationError(FredReplayError):
    def __init__(self, issues: list[ValidationIssue]):
        self.issues = issues
        summary = "; ".join(f"{issue.code}: {issue.message}" for issue in issues)
        super().__init__(summary)


class FredReplayResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    observations: list[ObservationRecord]
    signal: ExternalSignal
    normalization: SignalNormalizationResult
    event: EconomicEvent
    scenario: ScenarioResult
    manifest: IngestionManifest
    event_checksum: str
    causal_trace_checksum: str


def _validation_status(
    issues: list[ValidationIssue],
) -> str:
    severities = {issue.severity for issue in issues}
    if "error" in severities:
        return "error"
    if "warning" in severities:
        return "warning"
    return "valid"


def _parse_date(value: Any, field_name: str) -> date:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be an ISO date string")
    return date.fromisoformat(value)


def _source_for_record(
    registry: SourceRegistry,
    raw_record: RawSnapshotRecord,
) -> SourceDefinition:
    source = find_source_by_id(registry, raw_record.source_id)
    if source is None:
        raise UnknownSourceError(
            f"source_id '{raw_record.source_id}' is not enabled in registry "
            f"'{registry.registry_version}'"
        )
    if source.provider != "FRED":
        raise UnknownSourceError(
            f"source_id '{raw_record.source_id}' is not a FRED source"
        )
    if source.adapter_id != raw_record.adapter_version:
        raise FredReplayError(
            f"snapshot adapter '{raw_record.adapter_version}' does not match "
            f"registry adapter '{source.adapter_id}'"
        )
    return source


def observations_from_fred_payload(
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
                    message="FRED snapshot root must be an object.",
                )
            ]
        )

    raw_observations = payload.get("observations")
    if not isinstance(raw_observations, list):
        raise FredSnapshotValidationError(
            [
                ValidationIssue(
                    severity="error",
                    code="missing_observations",
                    message="FRED snapshot must contain an observations list.",
                )
            ]
        )

    vintage_date: date | None = None
    raw_vintage = payload.get("realtime_start")
    if raw_vintage is not None:
        try:
            vintage_date = _parse_date(raw_vintage, "realtime_start")
        except ValueError:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="invalid_vintage_date",
                    message="FRED realtime_start is not a valid ISO date.",
                )
            )

    parsed: list[tuple[date, float]] = []
    seen_dates: set[date] = set()
    for index, item in enumerate(raw_observations):
        if not isinstance(item, dict):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="invalid_observation",
                    message=f"Observation {index} is not an object.",
                )
            )
            continue
        try:
            observation_date = _parse_date(item.get("date"), "date")
        except (ValueError, TypeError):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="invalid_observation_date",
                    message=f"Observation {index} has an invalid date.",
                )
            )
            continue

        if observation_date in seen_dates:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="duplicate_observation",
                    message=(
                        f"FRED snapshot contains duplicate date "
                        f"{observation_date.isoformat()}."
                    ),
                )
            )
            continue
        seen_dates.add(observation_date)

        raw_value = item.get("value")
        if raw_value in (None, MISSING_FRED_VALUE):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="missing_value",
                    message=(
                        f"Observation {observation_date.isoformat()} has no usable "
                        "numeric value."
                    ),
                )
            )
            continue
        try:
            value = float(raw_value)
        except (TypeError, ValueError):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="non_numeric_value",
                    message=(
                        f"Observation {observation_date.isoformat()} is not numeric."
                    ),
                )
            )
            continue
        parsed.append((observation_date, value))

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
            observation_id=(
                f"{source.source_id}-{observation_date.isoformat()}"
            ),
            source_id=source.source_id,
            series_id=source.series_id,
            observation_date=observation_date,
            retrieved_at=raw_record.retrieved_at,
            vintage_date=vintage_date,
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


def replay_fred_snapshot(
    *,
    store: SnapshotStore,
    raw_record: RawSnapshotRecord,
    registry: SourceRegistry,
    graph: EconomicGraph,
    now: datetime | None = None,
) -> FredReplayResult:
    source = _source_for_record(registry, raw_record)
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
    payload = store.read(raw_record.relative_path, raw_record.checksum)
    replay_clock = now or datetime.now(timezone.utc)
    if replay_clock.tzinfo is None or replay_clock.utcoffset() is None:
        raise FredReplayError("replay clock must be timezone-aware")

    observations, issues = observations_from_fred_payload(
        payload=payload,
        source=source,
        raw_record=raw_record,
        now=replay_clock,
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
        canonical_json_bytes(
            scenario.view.causal_trace.model_dump(mode="json")
        )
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
